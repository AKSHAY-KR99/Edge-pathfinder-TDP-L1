# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import math
import re
from time import sleep

import pytz
import hashlib
import rollbar
import unicodedata

from urllib3.exceptions import MaxRetryError
from operator import itemgetter

from app import app
from uuid import uuid4
from addict import Dict
from base64 import b64decode, b64encode
from datetime import datetime, timedelta, date
from collections import Counter
from flask_restful import reqparse
import pandas as pd
import json
import os
from sumy.utils import get_stop_words
from sumy.nlp.stemmers import Stemmer
from sumy.nlp.tokenizers import Tokenizer
from sumy.parsers.plaintext import PlaintextParser
from sumy.summarizers.lsa import LsaSummarizer as Summarizer

from domain.commands import pathfinder_commands
from service_layer.controllers.dashboard.profile_analysis import ProfileAnalysisController
from service_layer.controllers.ds_controller import DSController
from service_layer.controllers.tenant_access_controller import TenantAccessController
from service_layer.exceptions.tdp_error import TdpErrorMessage as TEM, TdpErrorCode as TEC
from service_layer.exceptions.tdp_exceptions import CustomException, TdpException
from service_layer.services.entity.dashboard_entity_service import DashboardEntityService
from service_layer.services.entity_service import EntityService
from service_layer.uow.abstract_uow.elastic_uow import ElasticUoW
from service_layer.uow.elastic_uow.pathfinder_elastic_uow import PathfinderElasticUoW
from service_layer.uow.sql_uow.pathfinder_sql_uow import PathfinderSQLUoW
from service_layer.controllers.filters_controller import FiltersController
from service_layer.controllers.courses.CoursesController import EdCastController
from service_layer.controllers.rules_controller import RulesController
from service_layer.uow.abstract_uow.queue_uow import QueueUoW
from typing import List, Tuple
from dateutil import parser
from utils.collection_utils import string_date_converter
from utils.status_string import status_string
import requests

courses_controller = EdCastController(
    app.config['EDCAST_X_API_KEY'],
    app.config['EDCAST_SHARED_SECRET'],
    app.config['EDCAST_EMAIL']
)

profile_completion_controller = ProfileAnalysisController()
# If you are wondering why a select query is directly fetching the results, instead of accessing the Pathfinder Model or Repository
# 1) For every minor variation or where clause alteration that, is done we need to create new helper functions, which over a course of time with multiple clients will be come tedious to manage
# 2) Domain Models are not optimized for Read Operations.
# 3) Using the ORM directly could have performance implications, if the data size is huge.
# 4) Reads are bound to change over time, due new features being added or existing features being modified. We can eliminate a lot of code changes, if this is kept in SQL.


def get_ln_manager_details(candidate_id, tenant_id, result, uow: PathfinderSQLUoW, job_id=''):
    tenant_access_control = TenantAccessController(tenant_id)
    current_date = datetime.today().strftime('%Y-%m-%d')
    with uow:
        candidate_details = dict(result)
        is_project_manager_check_required = tenant_access_control.get_project_manager_required_param()
        if is_project_manager_check_required:
            job_data = None
            if job_id:
                job_data = get_job_details(job_id, tenant_access_control, uow)

            candidate_details['project_manager_details'] = []
            candidate_details['fully_bench'] = False
            if candidate_id:
                has_active_allocation, has_future_allocation, is_virtual_bench, is_rotation_eligible = candidate_eligibility_details(
                    candidate_id, uow)
                if not has_active_allocation:
                    candidate_details['fully_bench'] = True
                with PathfinderElasticUoW() as elastic:
                    existing_candidate_data = elastic.elastic_repo._get_candidate_by_id_tenants(candidate_id)
                if existing_candidate_data:
                    constructs = existing_candidate_data['_source'].get('project_candidate',[])
                    for construct_data in constructs:
                        if construct_data.get("end_date", "") >= current_date:
                            candidate_proj_data = uow.session.execute(
                                "SELECT project_manager_id from project_custom where project_id = :id",
                                dict(id=construct_data.get("project_id", ""))
                            ).first()
                            # Check if on virtual_bench/bench
                            if is_virtual_bench or has_active_allocation:
                                manager_ids = candidate_proj_data.project_manager_id if candidate_proj_data.project_manager_id else []
                                if manager_ids:
                                    candidate_details['project_manager_details'].extend(manager_ids)
            candidate_details['virtual_bench'] = is_virtual_bench
            proj_manager_data = []
            for proj_manager_id in list(set(candidate_details['project_manager_details'])):
                proj_manager_dict = {}
                proj_manager_dict['email'] = ''
                proj_manager_dict['last_name'] = ''
                proj_manager_dict['first_name'] = ''
                proj_manager_dict['id'] = proj_manager_id

                proj_manager_details = uow.session.execute(
                    "SELECT first_name,last_name,email FROM candidate WHERE candidate_id = :candidate_id",
                    dict(candidate_id=proj_manager_id)
                ).first()

                if proj_manager_details is not None:
                    proj_manager_dict['email'] = proj_manager_details.email
                    proj_manager_dict['last_name'] = proj_manager_details.last_name
                    proj_manager_dict['first_name'] = proj_manager_details.first_name
                proj_manager_data.append(proj_manager_dict)
            candidate_details['project_manager_details'] = proj_manager_data

        if candidate_details['line_manager_id'] is not None:
            line_manager_email = uow.session.execute(
                "SELECT first_name,last_name,email FROM candidate WHERE candidate_id = :candidate_id",
                dict(candidate_id=candidate_details['line_manager_id'])
            ).first()

            if line_manager_email is not None:
                candidate_details['line_manager_email'] = line_manager_email.email
                candidate_details['manager_last_name'] = line_manager_email.last_name
                candidate_details['manager_first_name'] = line_manager_email.first_name

                if check_bench_status(candidate_id, tenant_id, uow):
                    candidate_details['applying_jobs'] = True

                if rejected_status(candidate_id, tenant_id, uow):
                    candidate_details['rejected'] = True
                else:
                    candidate_details['rejected'] = False
            else:
                candidate_details['line_manager_email'] = None
                candidate_details['rejected'] = False
        else:
            candidate_details['line_manager_email'] = None
            candidate_details['rejected'] = False
        return candidate_details


def get_project_manager_count(candidate_id, job_id, uow: PathfinderSQLUoW):
    with uow:
        proj_mngr_count = uow.session.execute(
            "SELECT project_manager_approval_pending_count FROM candidate_application_custom "
            "WHERE candidate_id = :candidate_id AND"
            " job_id = :job_id",
            dict(
                candidate_id=candidate_id,
                job_id=job_id
            )
        ).first()

        project_manager_approval_pending_count = 0
        if proj_mngr_count is not None and proj_mngr_count.project_manager_approval_pending_count:
            project_manager_approval_pending_count = int(proj_mngr_count.project_manager_approval_pending_count)

    return project_manager_approval_pending_count


def set_project_manager_approval_count(candidate_id, job_id, proj_manager_count, uow: PathfinderSQLUoW, update=False):
    if update:
        app_status = uow.session.execute(
            "SELECT project_manager_approval_pending_count, application_status FROM candidate_application_custom "
            "WHERE candidate_id = :candidate_id AND"
            " job_id = :job_id",
            dict(
                candidate_id=candidate_id,
                job_id=job_id
            )
        ).first()
        if app_status is not None and app_status.application_status == 'approval_pending':
            project_manager_approval_pending_count = int(app_status.project_manager_approval_pending_count) if app_status.project_manager_approval_pending_count else 0
            if project_manager_approval_pending_count != 0:
                proj_manager_count = project_manager_approval_pending_count - 1

    if proj_manager_count or update:
        uow.session.execute(
            "UPDATE candidate_application_custom SET project_manager_approval_pending_count = '{proj_manager_count}'"
            " WHERE candidate_id = '{candidate_id}' AND job_id = '{job_id}'".format(
                proj_manager_count=proj_manager_count,
                candidate_id=candidate_id,
                job_id=job_id
            )
        )
        uow.commit()
    if not proj_manager_count:
        return True
    return False

def get_job_status(candidate_id, job_id, uow: PathfinderSQLUoW):
    app_status = uow.session.execute(
        "SELECT application_status FROM candidate_application_custom WHERE candidate_id = :candidate_id AND"
        " job_id = :job_id AND application_status = :rejected",
        dict(
            candidate_id=candidate_id,
            job_id=job_id,
            rejected='rejected'
        )
        ).first()
    return app_status

def get_candidate_by_id(candidate_id: str, minio_obj, uow: PathfinderSQLUoW, tenant_id: str):
    with uow:
        candidate_data = dict()
        candidate_result = list(uow.session.execute(
            "SELECT CAST(id AS VARCHAR) as id, candidate_id, first_name, last_name, email,"
            " title, to_char(date_of_joining, 'YYYY-MM-DD') AS date_of_joining,"
            " CAST(subsidiary_id AS VARCHAR) subsidiary_id, CAST(role_id AS VARCHAR) AS role_id,"
            " CAST(location_id AS VARCHAR) AS location_id, function, CAST(line_manager_id AS VARCHAR) AS "
            "line_manager_id, picture_url, resume_url,"
            " CAST(grade_id AS VARCHAR) AS grade_id,CAST(sub_grade_id AS VARCHAR) AS sub_grade_id, linkedin, twitter, stackoverflow, github, new_user, "
            "resume_ext, total_exp,applying_jobs, employment_type, "
            " resume_size, resume_uploaded_name,"
            " to_char(resume_uploaded_date, 'YYYY-MM-DD HH24:MI:SS') AS resume_uploaded_date,walkthrough_required FROM candidate"
            " WHERE candidate_id = :candidate_id",

            dict(candidate_id=candidate_id)  # The reason is mentioned below:
        ))
        if len(candidate_result) == 0:
            return {'response': False, 'message': 'No Candidate Details Found for Given Id'}
        for r in candidate_result:
            candidate_data = dict(r)

        # Grade Fetch
        grade_details = uow.session.execute(
            "SELECT grade_code FROM grade WHERE id = :id",
            dict(id=candidate_data['grade_id'])
        ).first()
        if grade_details is not None:
            candidate_data['grade'] = grade_details.grade_code
        else:
            candidate_data['grade'] = None

        # cdp mask Fetch
        tenant_access_control = TenantAccessController(tenant_id)
        cdp_mask_flag = tenant_access_control.get_cdp_mask()
        if cdp_mask_flag:
            cdp_mask = uow.session.execute(
                "SELECT cdp_mask FROM candidate_custom WHERE candidate_id = :candidate_id",
                dict(candidate_id=candidate_id)
            ).first()
            if cdp_mask is not None:
                candidate_data['cdp_mask'] = cdp_mask.cdp_mask
            else:
                candidate_data['cdp_mask'] = False

        #Sub Grade Fetch
        candidate_data['sub_grade'] = None
        if candidate_data.get('sub_grade_id', None):
            sub_grade_details = uow.session.execute(
                    "SELECT sub_grade_code FROM sub_grade WHERE id = :id",
                    dict(id=candidate_data['sub_grade_id'])
            ).first()
            if sub_grade_details.sub_grade_code is not None:
                candidate_data['sub_grade'] = sub_grade_details.sub_grade_code


        # Location Fetch
        location_details = uow.session.execute(
            "SELECT city, state FROM location where id = :id",
            dict(id=candidate_data['location_id'])
        ).first()
        if location_details is not None:
            candidate_data['city'] = location_details.city
            candidate_data['state'] = location_details.state
        else:
            candidate_data['city'] = None
            candidate_data['state'] = None
        role_fetch = uow.session.execute(
            "SELECT role_name FROM role WHERE id = :id",
            dict(id=candidate_data['role_id'])
        ).first()
        if role_fetch is not None:
            candidate_data['role_name'] = role_fetch.role_name
        else:
            candidate_data['role_name'] = None
        try:
            file_url_object = minio_obj.fetch(None, candidate_data['picture_url'], generate_url=True,
                                              minutes=5)
            if file_url_object['success']:
                candidate_data['picture_url'] = file_url_object['data']
            else:
                candidate_data['picture_url'] = None
        except:
            candidate_data['picture_url'] = None
        uow.session.close()
    return [candidate_data]


def get_job_details(job_id, tenant_access_control, uow: PathfinderSQLUoW):
    job_details = {}
    job_fetch = uow.session.execute(
        "SELECT title as designation, primary_skills as skill_classification,"
        "  CAST(project_id AS VARCHAR) as project_uuid,"
        " to_char(start_date, 'YYYY-MM-DD') as rr_start_date,"
        " to_char(end_date, 'YYYY-MM-DD') as rr_end_date,"
        "  CAST(grade_id AS VARCHAR) as grade_id,"
        "  CAST(role_id AS VARCHAR) as role_id,"
        " CAST(practice_id AS VARCHAR) as practice_id FROM job WHERE job_id = :id",
        dict(id=job_id)
    ).first()
    if job_fetch is not None:
        job_details['rr_start_date'] = job_fetch.rr_start_date
        job_details['rr_end_date'] = job_fetch.rr_end_date
        job_details['designation'] = job_fetch.designation
        job_details['skill_classification'] = job_fetch.skill_classification
        job_details['project_uuid'] = job_fetch.project_uuid

        if job_fetch.grade_id:
            grade_fetch = uow.session.execute(
                "SELECT grade_code as tier FROM grade WHERE id = :id",
                dict(id=job_fetch.grade_id)
            ).first()
            job_details['tier'] = grade_fetch.tier if grade_fetch is not None else None

        job_role_check = tenant_access_control.get_job_role_param()
        if job_role_check:
            role_fetch = uow.session.execute(
                "SELECT designation as project_role FROM job_custom WHERE job_id = :id",
                dict(id=job_id)
            ).first()
            job_details['project_role'] = role_fetch.project_role if role_fetch is not None else None
        else:
            if job_fetch.role_id:
                role_fetch = uow.session.execute(
                    "SELECT role_name as project_role FROM role WHERE id = :id",
                    dict(id=job_fetch.role_id)
                ).first()
                job_details['project_role'] = role_fetch.project_role if role_fetch is not None else None

        if job_fetch.practice_id:
            practice_fetch = uow.session.execute(
                "SELECT practice_name as practice FROM practice WHERE id = :id",
                dict(id=job_fetch.practice_id)
            ).first()
            job_details['practice'] = practice_fetch.practice if practice_fetch is not None else None
    return job_details


def get_project_details(project_uuid, job_id, tenant_access_control, uow):
    if not project_uuid:
        return {}

    project_details = {}
    project_fetch = uow.session.execute(
        "SELECT project_id, name as project_name,"
        "  CAST(account_id AS VARCHAR) as account_id,"
        " to_char(start_date, 'YYYY-MM-DD') as project_start_date,"
        " to_char(end_date, 'YYYY-MM-DD') as project_end_date"
        " FROM project_job WHERE id = :id",
        dict(id=project_uuid)
    ).first()

    if project_fetch is not None:
        project_details['project_start_date'] = project_fetch.project_start_date
        project_details['project_end_date'] = project_fetch.project_end_date
        project_details['project_id'] = project_fetch.project_id
        project_details['project_name'] = project_fetch.project_name

        if project_fetch.account_id:
            account_fetch = uow.session.execute(
                "SELECT account_name, account_id FROM account WHERE id = :id",
                dict(id=project_fetch.account_id)
            ).first()
            if account_fetch is not None:
                project_details['customer_id'] = account_fetch.account_id
                project_details['account_name'] = account_fetch.account_name
                project_details['customer_name'] = account_fetch.account_name

    group_sbu_check = tenant_access_control.get_sbu_present_param()
    if group_sbu_check:
        job_custom_fetch = uow.session.execute(
            "SELECT grp_sbu_id as group_sbu_id FROM job_custom WHERE job_id = :id",
            dict(id=job_id)
        ).first()

        if job_custom_fetch is not None:
            group_sbu_fetch = uow.session.execute(
                "SELECT group_sbu_name FROM group_sbu WHERE group_sbu_id = :id",
                dict(id=job_custom_fetch.group_sbu_id)
            ).first()
            project_details[
                'sbu_segment'] = group_sbu_fetch.group_sbu_name if group_sbu_fetch is not None else None
    return project_details


def fetch_candidate_metadata(candidate_id: str, uow: PathfinderSQLUoW, tenant_id, job_id=''):
    with uow:
        tenant_access_control = TenantAccessController(tenant_id)
        project_info_check = tenant_access_control.get_project_info_param()
        is_project_manager_check_required = tenant_access_control.get_project_manager_required_param()
        if project_info_check and job_id and job_id !='None':
            candidate_metadata = {}

            # RR Details
            job_data = get_job_details(job_id, tenant_access_control, uow)
            candidate_metadata['rr_id'] = job_id
            candidate_metadata['rr_start_date'] = job_data.get('rr_start_date', None)
            candidate_metadata['rr_end_date'] = job_data.get('rr_end_date', None)
            candidate_metadata['designation'] = job_data.get('designation', None)
            candidate_metadata['tier'] = job_data.get('tier', None)
            candidate_metadata['project_role'] = job_data.get('project_role', None)
            candidate_metadata['practice'] = job_data.get('practice', None)
            candidate_metadata['skill_classification'] = job_data.get('skill_classification', None)
            candidate_metadata['project_uuid'] = job_data.get('project_uuid', None)

            # Project Details

            proj_data = get_project_details(candidate_metadata['project_uuid'], job_id, tenant_access_control, uow)
            candidate_metadata['project_id'] = proj_data.get('project_id', None)
            candidate_metadata['project_name'] = proj_data.get('project_name', None)
            candidate_metadata['customer_id'] = proj_data.get('customer_id', None)
            candidate_metadata['customer_name'] = proj_data.get('customer_name', None)
            candidate_metadata['sbu_segment'] = proj_data.get('sbu_segment', None)
            candidate_metadata['account_name'] = proj_data.get('account_name', None)
            candidate_metadata['project_start_date'] = proj_data.get('project_start_date', None)
            candidate_metadata['project_end_date'] = proj_data.get('project_end_date', None)

            # Candidate Details

            candidate_metadata['current_project_id'] = None
            candidate_metadata['current_project_name'] = None
            candidate_metadata['current_customer_id'] = None
            candidate_metadata['current_customer_name'] = None
            candidate_metadata['current_sbu_segment'] = None
            candidate_metadata['current_account_name'] = None
            candidate_metadata['allocation_start_date'] = None
            candidate_metadata['allocation_end_date'] = None
            candidate_metadata['current_designation'] = None
            candidate_metadata['current_tier'] = None
            candidate_metadata['current_project_role'] = None
            candidate_metadata['current_practice'] = None
            candidate_metadata['current_skill_classification'] = None
            candidate_metadata['email'] = None
            candidate_metadata['first_name'] = None
            candidate_metadata['last_name'] = None
            candidate_metadata['applying_jobs'] = None
            candidate_metadata['applied_on'] = None
            candidate_metadata['line_manager_id'] = None
            candidate_metadata['line_manager_email'] = None
            candidate_metadata['manager_last_name'] = None
            candidate_metadata['manager_first_name'] = None

            candidate_project_fetch = None
            if candidate_metadata['rr_end_date']:
                candidate_project_fetch = uow.session.execute(
                    "SELECT project_id, project_name, skills,"
                    "  CAST(role_id AS VARCHAR) as role_id,"
                    " to_char(assignment_start_date, 'YYYY-MM-DD') as allocation_start_date,"
                    " to_char(assignment_end_date, 'YYYY-MM-DD') as allocation_end_date"
                    " FROM project_candidate WHERE candidate_id = :id"
                    " and assignment_start_date <= :rr_end_date"
                    " ORDER BY assignment_start_date DESC;",
                    dict(id=candidate_id, rr_end_date=candidate_metadata['rr_end_date'])
                ).first()
            else:
                current_date = datetime.today().strftime('%Y-%m-%d')
                candidate_project_fetch = uow.session.execute(
                    "SELECT project_id, project_name, skills,"
                    "  CAST(role_id AS VARCHAR) as role_id,"
                    " to_char(assignment_start_date, 'YYYY-MM-DD') as allocation_start_date,"
                    " to_char(assignment_end_date, 'YYYY-MM-DD') as allocation_end_date"
                    " FROM project_candidate WHERE candidate_id = :id"
                    " and assignment_start_date <= :current_date"
                    " ORDER BY assignment_start_date DESC;",
                    dict(id=candidate_id, current_date=current_date)
                ).first()

            if candidate_project_fetch is not None:
                candidate_metadata['current_project_id'] = candidate_project_fetch.project_id
                candidate_metadata['current_project_name'] = candidate_project_fetch.project_name
                candidate_metadata['allocation_start_date'] = candidate_project_fetch.allocation_start_date
                candidate_metadata['allocation_end_date'] = candidate_project_fetch.allocation_end_date
                candidate_metadata['current_skill_classification'] = candidate_project_fetch.skills
                if candidate_project_fetch.project_id:
                    account_id_fetch = uow.session.execute(
                        "SELECT account_id FROM project_job WHERE project_id = :id",
                        dict(id=candidate_project_fetch.project_id)
                    ).first()

                    if account_id_fetch is not None and account_id_fetch.account_id:
                        account_fetch = uow.session.execute(
                            "SELECT account_name, account_id FROM account WHERE id = :id",
                            dict(id=account_id_fetch.account_id)
                        ).first()
                        if account_fetch is not None:
                            candidate_metadata['current_customer_id'] = account_fetch.account_id
                            candidate_metadata['current_customer_name'] = account_fetch.account_name
                            candidate_metadata['current_account_name'] = account_fetch.account_name

                if candidate_project_fetch.role_id:
                    role_fetch = uow.session.execute(
                        "SELECT role_name FROM role WHERE id = :id",
                        dict(id=candidate_project_fetch.role_id)
                    ).first()
                    candidate_metadata['current_project_role'] = role_fetch.role_name if role_fetch is not None else None

            result = uow.session.execute(
                "SELECT cnd.email, cnd.first_name, cnd.last_name, cnd.applying_jobs, "
                "CAST(cnd.role_id AS VARCHAR) AS role_id, CAST(cnd.grade_id AS VARCHAR) AS grade_id,"
                " to_char(app.applied_on, 'YYYY-MM-DD') AS applied_on, CAST(cnd.line_manager_id AS VARCHAR) AS line_manager_id"
                " FROM candidate cnd left outer join applications app on cnd.candidate_id = app.candidate_id"
                " WHERE cnd.candidate_id"
                " = :candidate_id",
                dict(candidate_id=candidate_id)
            ).first()

            if result is not None:
                if is_project_manager_check_required:
                    line_manager_details = get_ln_manager_details(candidate_id, tenant_id, result, uow, job_id)
                else:
                    line_manager_details = get_ln_manager_details(candidate_id, tenant_id, result, uow)
                candidate_metadata.update(line_manager_details)
                candidate_metadata['applied_on'] = result.applied_on if result is not None else None

                tier_info_fetch = uow.session.execute(
                    "SELECT grade_code FROM grade WHERE id = :grade_id",
                    dict(grade_id=result.grade_id)
                ).first()

                if tier_info_fetch is not None and candidate_project_fetch is not None:
                    candidate_metadata['current_tier'] = tier_info_fetch.grade_code

                designation_info_fetch = uow.session.execute(
                    "SELECT role_name FROM role WHERE id = :role_id",
                    dict(role_id=result.role_id)
                ).first()

                if designation_info_fetch is not None and candidate_project_fetch is not None:
                    candidate_metadata['current_designation'] = designation_info_fetch.role_name
        else:
            result = uow.session.execute(
                "SELECT cnd.email, cnd.first_name, cnd.last_name, cnd.applying_jobs,"
                " to_char(app.applied_on, 'YYYY-MM-DD') AS applied_on, CAST(cnd.line_manager_id AS VARCHAR) AS line_manager_id"
                " FROM candidate cnd left outer join applications app on cnd.candidate_id = app.candidate_id"
                " WHERE cnd.candidate_id"
                " = :candidate_id",
                dict(candidate_id=candidate_id)
            ).first()
            if result is not None:
                if is_project_manager_check_required:
                    candidate_metadata = get_ln_manager_details(candidate_id, tenant_id, result, uow, job_id)
                else:
                    candidate_metadata = get_ln_manager_details(candidate_id, tenant_id, result, uow)
            else:
                return {'response': False, 'message': 'Candidate not found'}

        # grade_fetch = uow.session.execute(
        #     "SELECT grade_code, level FROM grade WHERE id = :id",
        #     dict(id=result.grade_id)
        # ).first()
        # if grade_fetch is not None:
        #     candidate_metadata['grade'] = grade_fetch.grade_code
        #     candidate_metadata['grade_level'] = grade_fetch.level
        # else:
        #     candidate_metadata['grade'] = None
        #     candidate_metadata['grade_level'] = None
        # candidate_project = uow.session.execute(
        #     "SELECT to_char(max(assignment_end_date), 'YYYY-MM-DD')as assignment_end_date,"
        #     " to_char(max(assignment_start_date), 'YYYY-MM-DD') as assignment_start_date FROM project_candidate"
        #     " WHERE candidate_id = :candidate_id",
        #     dict(candidate_id=candidate_id)
        # ).first()
        # if candidate_project is not None:
        #     candidate_metadata['assignment_end_date'] = candidate_project.assignment_end_date
        #     candidate_metadata['assignment_start_date'] = candidate_project.assignment_start_date
        # else:
        #     candidate_metadata['assignment_end_date'] = None
        #     candidate_metadata['assignment_start_date'] = None
        # job_application = uow.session.execute(
        #     "SELECT count(*) as app_count FROM applications WHERE candidate_id = :candidate_id AND application_status = 'applied'",
        #     dict(candidate_id=candidate_id)
        # ).first()
        # if job_application is not None:
        #     candidate_metadata['active_job_applications'] = job_application.app_count
        # else:
        #     candidate_metadata['active_job_applications'] = None
        # job_rejections = uow.session.execute(
        #     "SELECT count(*) as app_count FROM applications WHERE candidate_id = :candidate_id AND application_status = 'rejected'",
        #     dict(candidate_id=candidate_id)
        # ).first()
        # if job_rejections is not None:
        #     if job_rejections.app_count > 0:
        #         candidate_metadata['previously_rejected'] = True
        #     else:
        #         candidate_metadata['previously_rejected'] = False
        # else:
        #     candidate_metadata['previously_rejected'] = False
        return {'response': True, 'results': candidate_metadata}


def fetch_job_custom_metadata(job_id: str,  uow: PathfinderSQLUoW, tenant_id: str):
    with uow:
        rm_list = []
        #Fix the below two lines once deployed in QA
        if tenant_id == 'pathfinder-hcl':
            qry_ = f"""
            select resource_manager_ids, tpg_manager_ids, admin_ids from job_custom where job_id = '{job_id}'
            """
        if tenant_id == 'pathfinder-virtusa':
            qry_ = f"""
            select resource_manager_ids from job_custom where job_id = '{job_id}'
            """
        job_custom_result = uow.session.execute(qry_).first()
        if job_custom_result:
            manager_ids = ','.join([manager_id for manager_id in dict(job_custom_result).values() if manager_id])
            for rm_id in set(str(manager_ids).split(',')):
                candidate_metadata = {}
                qry_ = f"""
                        select first_name, last_name, email, candidate_id from candidate where candidate_id = '{rm_id}'
                        """
                candidate_result = uow.session.execute(qry_).first()
                qry_ = f"""
                        select jb.job_id, jb.title, to_char(app.applied_on, 'YYYY-MM-DD') AS applied_on from job jb
                        join applications app on jb.job_id = app.job_id WHERE jb.job_id = '{job_id}'

                        """
                applications_result = uow.session.execute(qry_).first()
                if candidate_result:
                    candidate_metadata["first_name"] = candidate_result.first_name
                    candidate_metadata["last_name"] = candidate_result.last_name
                    candidate_metadata["email"] = candidate_result.email
                    candidate_metadata["candidate_id"] = candidate_result.candidate_id
                    candidate_metadata['resource_manager_email'] = candidate_result.email
                    candidate_metadata['manager_last_name'] = candidate_result.last_name
                    candidate_metadata['manager_first_name'] = candidate_result.first_name
                if applications_result:
                    candidate_metadata["job_id"] = applications_result.job_id
                    candidate_metadata["title"] = applications_result.title
                    candidate_metadata["applied_on"] = str(applications_result.applied_on)
                rm_list.append(candidate_metadata)
                uow.session.close()
            return {'response': True, 'results': rm_list, 'job_managers_ids':dict(job_custom_result)}
        else:
            rm_list.append({})
            return {'response': False, 'message': 'Candidate not found', "results": rm_list, 'job_managers_ids':{}}


def get_picture_obj(candidate_id:str,uow: PathfinderSQLUoW ):
    fetch_pic_obj = uow.session.execute(
        "SELECT picture_url FROM candidate"
        " WHERE candidate_id = :candidate_id",
        dict(candidate_id=candidate_id)
    ).first()
    return {'response': True, 'result': fetch_pic_obj}


def fetch_job_metadata(job_id: str, uow: PathfinderSQLUoW):
    with uow:
        job_details = {}
        fetch_job = uow.session.execute(
            "SELECT g.grade_code, to_char(j.start_date, 'YYYY-MM-DD'), j.experience_lower FROM job j"
            " INNER JOIN grade g ON j.grade_id=g.id"
            " WHERE job_id = :job_id",
            dict(job_id=job_id)
        ).first()
        if fetch_job is not None:
            job_details = dict(fetch_job)
            return {'response': True, 'results': [job_details]}
        else:
            return {'response': False, 'message': 'Job does not exist'}


def get_skills_by_candidate_id(candidate_id: str, uow: PathfinderSQLUoW):
    skills = []
    with uow:
        _skills_result = EntityService.get_skill_by_candidate_id(candidate_id, uow)
        skills = [dict(skill) for skill in _skills_result]
    return skills


def get_applied_jobs_by_candidate_id(candidate_id: str, uow: PathfinderSQLUoW):
    with uow:
        results = list(uow.session.execute(
            "SELECT jb.job_id,jb.posted_date as posted_date, jb.title as job_title, loc.city, loc.country,acc.account_name,"
            " prj.name as project_name, jb.open_positions, ap.application_status, ap.rejection_reason,"
            "ap.applied_on AS applied_on FROM job jb"
            " INNER JOIN location loc ON jb.location_id=loc.id INNER JOIN account acc ON"
            " jb.account_id=acc.id INNER JOIN project_job prj ON"
            " jb.project_id=prj.id  INNER JOIN (select candidate_id, job_id,"
            " application_status, rejection_reason, applied_on from applications"
            " where candidate_id=:candidate_id"
            " UNION "
            " select candidate_id, job_id, application_status, null as"
            " rejection_reason,applied_on from"
            " candidate_application_custom CAC where"
            " CAC.job_id NOT IN (select job_id from applications where"
            " candidate_id=:candidate_id) AND CAC.candidate_id=:candidate_id) ap"
            " on jb.job_id = ap.job_id WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        result = [dict(r) for r in results]
        final_result = []

        fetch_bookmark = list(uow.session.execute(
            "SELECT CAST(id AS VARCHAR) AS bookmark_id, job_id from bookmark where candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        bookmarked_jobs = {}
        if len(fetch_bookmark) > 0:
            for bookmark in fetch_bookmark:
                bookmarked_jobs[str(bookmark[1])] = {'bookmarked': True, 'bookmark_id': bookmark[0]}

        for job in result:
            applicants = uow.session.execute(
                "SELECT count(job_id) AS applicants_count FROM applications WHERE job_id = :job_id",
                dict(job_id=job['job_id'])
            ).first()

            if applicants is None:
                applicants_count = 0
            else:
                applicants_count = applicants.applicants_count

            if job['job_id'] in bookmarked_jobs.keys():
                bookmarked = bookmarked_jobs[job['job_id']]['bookmarked']
                bookmark_id = bookmarked_jobs[job['job_id']]['bookmark_id']
            else:
                bookmarked = None
                bookmark_id = None

            if job['applied_on'] is not None:
                job['applied_on'] = job['applied_on'].strftime("%Y-%m-%d")
            if job['posted_date'] is not None:
                job['posted_date'] = job['posted_date'].strftime("%Y-%m-%d")

            temp = {'job_id': job['job_id'],
                    'card_details': {
                        'job_title': job['job_title'],
                        'applicants_count': applicants_count,
                        'city': job['city'],
                        'country': job['country'],
                        'account_name': job['account_name'],
                        'project_name': job['project_name'],
                        'open_positions': job['open_positions'],
                        'applied_on': str(job['applied_on']),
                        "bookmarked": bookmarked,
                        "bookmark_id": bookmark_id,
                        'application_status': job['application_status'],
                        'rejection_reason': job['rejection_reason'],
                        'posted_date': str(job['posted_date'])
                    }
                    }
            final_result.append(temp)
        uow.session.close()
        final_result = sorted(
            final_result,
            key=lambda job: (
                job['card_details']['applied_on'] is not None,
                job['card_details']['applied_on']
            ),
            reverse=True
        )

        return final_result


def get_applied_jobs_by_candidate_id_2(candidate_id: str, uow: PathfinderSQLUoW, withdrawn_job_ids: list, elastic: ElasticUoW):
    tenants = app.config['ETC'].get('tenants_require_feedback_loop', []) if app.config['APP_MODE'] != 'dev' \
        else eval(app.config['ETC'].get('tenants_require_feedback_loop', []))
    with uow:
        results = list(uow.session.execute(
        "SELECT jb.job_id,jb.posted_date as posted_date, jb.title as job_title, loc.city, loc.country,acc.account_name,"
        " prj.name as project_name, jb.open_positions, ap.application_status,ap.rejection_reason,ap.iwo_status,ap.reason,"
        " ap.applied_on AS applied_on FROM job jb"
        " Left Outer JOIN location loc ON jb.location_id=loc.id Left Outer JOIN account acc ON"
        " jb.account_id=acc.id Left Outer JOIN project_job prj ON"
        " jb.project_id=prj.id  Left Outer JOIN (select df_ap.candidate_id, df_ap.job_id,"
        " df_ap.application_status, df_ap.rejection_reason, df_ap.applied_on, cac.iwo_status, cac.reason from applications df_ap"
        " Left Outer JOIN candidate_application_custom cac ON df_ap.candidate_id=cac.candidate_id AND df_ap.job_id=cac.job_id"
        " where df_ap.candidate_id=:candidate_id"
        " UNION "
        " select candidate_id, job_id, application_status, null as"
        " rejection_reason,applied_on, iwo_status, reason from"
        " candidate_application_custom CAC where CAC.candidate_id=:candidate_id"
        " UNION"
        " select candidate_id, job_id, 'expressed_intereset' as application_status,"
        " null as rejection_reason,applied_on, null as iwo_status, null as reason from express_interest"
        " WHERE candidate_id=:candidate_id) ap"
        " on jb.job_id = ap.job_id WHERE candidate_id = :candidate_id",
        dict(candidate_id=candidate_id)
        ))
        result = []
        applied_on = {}
        applied_job_id_list = []
        for r in results:
            r = dict(r)
            if r.get('application_status') != 'expressed_intereset':
                result.append(r)
            applied_job_id_list.append(r['job_id'])
            if r.get('applied_on', None) is not None:
                if r.get('application_status') == 'withdraw':
                    continue
                applied_on.setdefault(r.get('job_id'), set()).add(r.get('applied_on').strftime("%Y-%m-%d %H:%M:%S.%f"))

        fetch_bookmark = list(uow.session.execute(
            "SELECT CAST(id AS VARCHAR) AS bookmark_id, job_id from bookmark where candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        bookmarked_jobs = {}
        if len(fetch_bookmark) > 0:
            for bookmark in fetch_bookmark:
                bookmarked_jobs[str(bookmark[1])] = {'bookmarked': True, 'bookmark_id': bookmark[0]}

        final_result = []
        if reqparse.request.headers.get('TENANT-ID') in tenants:
            candidate_job = list(uow.session.execute(
                "SELECT job_id, candidate_id, job_allocation_percent, constructs FROM job_custom WHERE candidate_id = "
                ":candidate_id",
                dict(candidate_id=candidate_id)
            ))
        for job in result:
            if job['job_id'] in withdrawn_job_ids and job['application_status'] == 'withdraw':
                continue
            if job['job_id'] in applied_on:
                if job.get("applied_on"):
                    if max(applied_on.get(job['job_id'])) != job.get('applied_on').strftime("%Y-%m-%d %H:%M:%S.%f"):
                        continue
            applicants = uow.session.execute(
                "SELECT count(job_id) AS applicants_count FROM applications WHERE job_id = :job_id",
                dict(job_id=job['job_id'])
            ).first()

            if applicants is None:
                applicants_count = 0
            else:
                applicants_count = applicants.applicants_count

            if job['job_id'] in bookmarked_jobs.keys():
                bookmarked = bookmarked_jobs[job['job_id']]['bookmarked']
                bookmark_id = bookmarked_jobs[job['job_id']]['bookmark_id']
            else:
                bookmarked = None
                bookmark_id = None

            if job['applied_on'] is not None:
                job['applied_on'] = job['applied_on'].strftime("%Y-%m-%d")
            if job['posted_date'] is not None:
                job['posted_date'] = job['posted_date'].strftime("%Y-%m-%d")

            # Fix the application status properly.
            temp = {'job_id': job['job_id'],
                    'card_details': {
                        'job_title': job['job_title'],
                        'applicants_count': applicants_count,
                        'city': job['city'],
                        'country': job['country'],
                        'account_name': job['account_name'],
                        'project_name': job['project_name'],
                        'open_positions': job['open_positions'],
                        'applied_on': str(job['applied_on']),
                        "bookmarked": bookmarked,
                        "bookmark_id": bookmark_id,
                        'application_status': job['iwo_status'] if job['iwo_status'] else (
                            'applied' if job['application_status'] == 'approved' else job['application_status']),
                        'rejection_reason': job['rejection_reason'],
                        'reason': job.get('reason'),
                        'posted_date': str(job['posted_date'])
                        }
                    }
            job_application_status = temp['card_details']['application_status']

            # Taking Current jobs start_date and end_date for checking current application status of job
            job_data = uow.session.execute(
                "SELECT job_id, start_date, end_date, demand_status FROM job WHERE job_id = :job_id",
                dict(job_id=job['job_id'])
            ).first()

            if reqparse.request.headers.get('TENANT-ID') in tenants:
                current_job = uow.session.execute(
                    "SELECT job_id, job_allocation_percent, constructs FROM job_custom WHERE job_id = :job_id",
                    dict(job_id=job['job_id'])
                ).first()
                selected_job_details = list(uow.session.execute(
                    "SELECT job_id, candidate_id, job_allocation_percent, constructs FROM job_custom WHERE job_id IN "
                    "(select job_id from job where demand_status IN :demand_status AND job_id = :job_id)",
                    dict(demand_status=('fulfilled', 'Fulfilled'), job_id=job['job_id'])
                ))
                # Fulfilled job application
                if (selected_job_details is not None or selected_job_details != []) or \
                        (candidate_job is not None or candidate_job != []) and current_job is not None:
                    job_application_status = fetch_job_application_status(candidate_job, selected_job_details, job,
                                                                          candidate_id, applied_job_id_list,
                                                                          current_job,
                                                                          job_data, uow, elastic)

                # Cancelled or Expired job status
                current_date = date.today()
                job_end_date = job_data['end_date']
                if current_date > job_end_date and job_application_status not in ['selected',
                                                                                  'Job Fulfilled and Closed']:
                    job_application_status = 'Job Expired - Inactive'
                else:
                    if job_data['demand_status'] == 'close' or job_data['demand_status'] == 'cancelled':
                        job_application_status = 'Job Cancelled - Inactive'

                # Here, for each API calls it updates the all applied jobs application_status.
                # it causes performance of API. So the application_status not updating in database.
                # The application_status displaying only in the response.

                if str(job_application_status).lower() == "approved":
                    temp['card_details']['application_status'] = "applied"
                else:
                    temp['card_details']['application_status'] = job_application_status
                if job_application_status in status_string:
                    temp['card_details']['application_status'] = status_string[job_application_status]
            final_result.append(temp)

        final_result = sorted(
            final_result,
            key=lambda job: (
                job['card_details']['applied_on'] is not None,
                job['card_details']['applied_on']
            ),
            reverse=True
        )
        return final_result


def get_withdrawn_job_id_by_candidate_id(candidate_id: dict ,uow: PathfinderSQLUoW):
    with uow:
        result = uow.session.execute(
            """SELECT job_id, application_status,applied_on FROM applications WHERE candidate_id = :candidate_id
            UNION
            SELECT job_id, application_status, applied_on FROM candidate_application_custom WHERE
            candidate_id = :candidate_id
            """,
            dict(candidate_id=candidate_id)
        )
        if result is not None:
            result_df = pd.DataFrame(list(result),columns=['job_id','application_status', 'applied_on'])
            result_df = result_df.sort_values(by=['applied_on'], ascending=False).drop_duplicates(subset=['job_id'])
            result_df = result_df.loc[result_df['application_status'] == 'withdraw']
            return list(result_df['job_id'].values)
        return []


def get_projects_by_candidate_id(candidate_id: str, uow: PathfinderSQLUoW):
    with uow:
        results = list(uow.session.execute(
            "SELECT CAST(pc.id AS VARCHAR) AS id, pc.candidate_id, pc.project_id, pc.project_name,"
            " to_char(pc.assignment_start_date, 'YYYY-MM-DD')"
            " AS assignment_start_date, to_char(pc.assignment_end_date, 'YYYY-MM-DD') AS assignment_end_date,"
            " pc.is_current_employee, pc.skills, CAST(pc.role_id AS VARCHAR) AS role_id, pc.responsibilities, pc.parsed_role_name,"
            "CAST(pc.account_id AS VARCHAR) as account_id, pc.allocation_percentage, pc.members FROM "
            " project_candidate pc"
            " WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        uow.session.close()
        if len(results) > 0:
            return_results = []
            for r in results:
                temp = dict(r)
                if temp['account_id'] is not None:
                    account_fetch = uow.session.execute(
                        "SELECT account_name FROM account WHERE id = :id",
                        dict(id=temp['account_id'])
                    ).first()
                    if account_fetch is not None:
                        temp['account_name'] = account_fetch.account_name
                    else:
                        temp['account_name'] = ''
                member_list = []
                if temp['members'] is not None:
                    for member in temp['members']:
                        member_details = uow.session.execute(
                            "SELECT first_name, last_name FROM candidate WHERE candidate_id = :candidate_id",
                            dict(candidate_id=member)
                        ).first()
                        if member_details is not None:
                            member_list.append(
                                {
                                    'candidate_id': member,
                                    'first_name': member_details.first_name,
                                    'last_name': member_details.last_name
                                }
                            )
                temp['members'] = member_list
                return_results.append(temp)
            return return_results
        else:
            return False


def get_certificates_by_candidate_id(candidate_id: str, minio_obj, uow: PathfinderSQLUoW):
    certificate_list = []
    with uow:
        _candidate_exists, _candidate = EntityService.get_candidate_data_by_candidate_id(candidate_id, uow)
        if not _candidate_exists:
            raise TdpException(TEM.CANDIDATE_NOT_FOUND_SQL, TEC.CANDIDATE_NOT_FOUND_SQL)

        _certificates = EntityService.get_certificate_by_candidate_id(candidate_id, uow)
        for _certificate in _certificates:
            temp = dict(_certificate)
            try:
                file_url_object = minio_obj.fetch(
                    None, temp['image_url'], generate_url=True, minutes=5
                )
                if file_url_object['success']:
                    temp['image_url'] = file_url_object['data']
            except:
                temp['image_url'] = None
            certificate_list.append(temp)

    return certificate_list


def get_education_by_candidate_id(candidate_id: str, uow: PathfinderSQLUoW):
    with uow:
        results = list(uow.session.execute(
            "SELECT CAST(ed.id AS VARCHAR) AS id, ed.candidate_id, ed.institute, ed.course, to_char(ed.start_date,"
            " 'YYYY-MM-DD') AS start_date, to_char(ed.end_date, 'YYYY-MM-DD') AS end_date,"
            " CAST(ed.location_id AS VARCHAR) as location_id, ed.score, ed.studying from education ed WHERE"
            " ed.candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        if len(results) > 0:
            educations = []
            for edu in results:
                temp = dict(edu)
                if temp['location_id'] is not None:
                    location = uow.session.execute(
                        "SELECT CONCAT_WS(' | ',city,country) as city FROM location WHERE id = :location_id",
                        dict(location_id=temp['location_id'])
                    ).first()
                    if location is not None:
                        temp['city'] = location.city
                    else:
                        temp['city'] = None
                else:
                    temp['city'] = None
                educations.append(temp)
            uow.session.close()
            return educations
        else:
            return False


def get_work_experience_by_candidate_id(candidate_id: str, uow: PathfinderSQLUoW):
    with uow:
        results = list(uow.session.execute(
            "SELECT CAST(we.id AS VARCHAR) AS id, we.candidate_id, we.title, to_char(we.start_date, 'YYYY-MM-DD')"
            " AS start_date, to_char(we.end_date, 'YYYY-MM-DD') AS end_date,we.company, we.employment_type,"
            " CAST(we.location AS VARCHAR) AS location_id, we.responsibilities, we.current_working_status from work_experience we WHERE"
            " we.candidate_id = :candidate_id ORDER BY we.start_date DESC",
            dict(candidate_id=candidate_id)
        ))
        uow.session.close()
        if len(results) > 0:
            work_experience = []
            for work in results:
                temp = dict(work)
                if temp['location_id'] is not None:
                    location = uow.session.execute(
                        "SELECT CONCAT_WS(' | ',city,country) as city FROM location WHERE id = :location_id",
                        dict(location_id=temp['location_id'])
                    ).first()
                    if location is not None:
                        temp['city'] = location.city
                    else:
                        temp['city'] = None
                else:
                    temp['city'] = None
                if temp['end_date'] is None:
                    current_working_status = True
                else:
                    current_working_status = False
                temp['current_working_status'] = current_working_status
                work_experience.append(temp)
            uow.session.close()
            return work_experience
        else:
            return False


def get_candidate_preferences_by_id(candidate_id: str, uow: PathfinderSQLUoW):
    with uow:
        preferences_results = list(uow.session.execute(
            "SELECT CAST(id AS VARCHAR), candidate_id from preferences WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        preferences = dict()
        accounts = list()
        functions = list()
        grades = list()
        locations = list()
        managers = list()
        roles = list()
        skills = list()
        titles = list()
        preferences_id = None
        if len(preferences_results) > 0:
            for pref in preferences_results:
                preferences = dict(pref)
            preferences_id = preferences['id']
            accounts_results = list(uow.session.execute(
                "SELECT CAST(a.id AS VARCHAR) AS id, CAST(a.account_id as VARCHAR) AS internal_id, acc.account_id AS"
                " account_id, acc.account_name AS account_name FROM account_preferences a INNER JOIN account acc ON"
                " a.account_id = acc.id WHERE preferences_id = :preference_id",
                dict(preference_id=preferences['id'])
            ))

            if len(accounts_results) > 0:
                for acc in accounts_results:
                    temp = {
                        'internal_id': acc['internal_id'],
                        'account_id': acc['account_id'],
                        'name': acc['account_name']
                    }
                    accounts.append(temp)

            function_results = list(uow.session.execute(
                "SELECT CAST(a.id AS VARCHAR) AS id, CAST(a.function_id as VARCHAR) AS internal_id, acc.function_name"
                " AS function_name FROM function_preferences a INNER JOIN function acc ON a.function_id = acc.id WHERE"
                " preferences_id = :preference_id",
                dict(preference_id=preferences['id'])
            ))

            if len(function_results) > 0:
                for func in function_results:
                    temp = {
                        'internal_id': func['internal_id'],
                        'name': func['function_name']
                    }
                    functions.append(temp)

            grades_list = list(uow.session.execute(
                "SELECT CAST(a.id AS VARCHAR) AS id, CAST(a.grade_id as VARCHAR) AS internal_id, acc.grade_code"
                " AS grade_code FROM grade_preferences a INNER JOIN grade acc ON a.grade_id = acc.id WHERE"
                " preferences_id = :preference_id",
                dict(preference_id=preferences['id'])
            ))

            if len(grades_list) > 0:
                for grade in grades_list:
                    temp = {
                        'internal_id': grade['internal_id'],
                        'name': grade['grade_code'],
                    }
                    grades.append(temp)

            locations_results = list(uow.session.execute(
                "SELECT CAST(a.id AS VARCHAR) AS id, CAST(a.location_id as VARCHAR) AS internal_id, acc.city AS city, "
                "acc.state AS state, acc.country AS country"
                " FROM location_preferences a INNER JOIN location acc ON a.location_id = acc.id WHERE"
                " preferences_id = :preference_id",
                dict(preference_id=preferences['id'])
            ))
            if len(locations_results) > 0:
                for location in locations_results:
                    temp = {
                        'internal_id': location['internal_id'],
                        'name': location['city']+'|'+location['state']+'|'+location['country']
                    }
                    locations.append(temp)

            manager_results = list(uow.session.execute(
                "SELECT CAST(a.id AS VARCHAR) AS id, CAST(a.manager_id as VARCHAR) AS internal_id, acc.first_name AS"
                " first_name, acc.last_name AS last_name FROM manager_preferences a INNER JOIN candidate acc ON"
                " a.manager_id = acc.candidate_id WHERE preferences_id = :preference_id",
                dict(preference_id=preferences['id'])
            ))

            if len(manager_results) > 0:
                for manager in manager_results:
                    temp = {
                        'internal_id': manager['internal_id'],
                        'name': manager['first_name'] + ' ' + manager['last_name']
                    }
                    managers.append(temp)

            skill_results = list(uow.session.execute(
                "SELECT CAST(id AS VARCHAR) AS id, "
                "skill_name FROM skill_preferences"
                " WHERE preferences_id = :preference_id",
                dict(preference_id=preferences['id'])
            ))

            if len(skill_results) > 0:
                for skill in skill_results:
                    if skill['skill_name'] is not None:
                        skills.append(skill['skill_name'])

            role_results = list(uow.session.execute(
                "SELECT CAST(a.id AS VARCHAR) AS id, CAST(a.role_id as VARCHAR) AS internal_id, acc.role_id AS role_id,"
                " acc.role_name AS role_name FROM role_preferences a INNER JOIN role acc ON a.role_id = acc.id WHERE"
                " preferences_id = :preference_id",
                dict(preference_id=preferences['id'])
            ))
            if len(role_results) > 0:
                for role in role_results:
                    temp = {
                        'internal_id': role['internal_id'],
                        'role_id': role['role_id'],
                        'name': role['role_name']
                    }
                    roles.append(temp)

            title_results = list(uow.session.execute(
                "SELECT CAST(id AS VARCHAR) AS id, "
                "title AS title_name FROM title_preferences "
                "WHERE preferences_id = :preference_id",
                dict(preference_id=preferences['id'])
            ))
            if len(title_results) > 0:
                for title in title_results:
                    titles.append(title['title_name'])

        return_data = {
            'preferences_id': preferences_id,
            'candidate_id': candidate_id,
            'accounts': accounts,
            'functions': functions,
            'grades': grades,
            'locations': locations,
            'managers': managers,
            'skills': skills,
            'roles': roles,
            'titles': titles
        }
        uow.session.close()
        preference_set = False
        message = "Please set your preference."
        for k_, value in return_data.items():
            if value:
                if k_ not in ["preferences_id","candidate_id"]:
                    if len(value) > 0:
                        preference_set = True
                        message = ""
        return_data['preference_set'] = preference_set
        return_data['message'] = message
        return [return_data]


def get_primary_secondary_skills(candidate_id: str, uow: PathfinderSQLUoW, ds_services: DSController):
    """
    It will fetch primary and secondary skills from skill table by candidate_id.

    code example:
        _skills_list_len, primary_skills, secondary_skills = get_primary_secondary_skills(
            candidate_id, uow, ds_services
        )

        if _skills_list_len == 0:
            return {'response': False, 'message': 'No skills found on profile'}

    Parameters:
        candidate_id (str): candidate id.
        uow (PathfinderSQLUoW): Pathfinder sql uow.
        ds_services (DSController): Data Science Controller service.
    Returns:
        len(skills_list), primary_skills, secondary_skills
    Raises:
        None
    """
    skills_list = list(uow.session.execute(
        """SELECT name, skill_type, proficiency, last_used_month, last_used_year 
        FROM skill WHERE candidate_id = :candidate_id""",
        dict(candidate_id=candidate_id)
    ))
    primary_skills = []
    secondary_skills = []
    if len(skills_list) > 0:
        for skill in skills_list:
            if skill.skill_type == 'primary':
                temp = dict()
                temp['skill_name'] = skill.name
                try:
                    temp['skill_proficiency'] = ds_services.proficiency_mapping[skill.proficiency]
                    temp['last_used'] = str(skill.last_used_month) + '-' + str(skill.last_used_year)
                except KeyError:
                    temp['skill_proficiency'] = None
                    temp['last_used'] = None
                primary_skills.append(temp)
            else:
                temp = dict()
                temp['skill_name'] = skill.name
                try:
                    temp['skill_proficiency'] = ds_services.proficiency_mapping[skill.proficiency]
                    temp['last_used'] = str(skill.last_used_month) + '-' + str(skill.last_used_year)
                except KeyError:
                    temp['skill_proficiency'] = None
                    temp['last_used'] = None
                secondary_skills.append(temp)
    return len(skills_list), primary_skills, secondary_skills


def get_specialization_by_id(candidate_id: str, ds_services: DSController, uow: PathfinderSQLUoW):
    with uow:
        specialization_results = list(uow.session.execute(
            """SELECT CAST(a.id AS VARCHAR) AS id, a.candidate_id, a.specialization_name, a.specialization_reason,
            a.specialization_interest, b.skill_name, b.skill_type, b.skill_proficiency FROM specialization a
            INNER JOIN specialization_skills b ON a.id = b.specialization_id WHERE candidate_id = :candidate_id
            AND active = TRUE""", dict(candidate_id=candidate_id)
        ))
        _specialization_ids = tuple({specialization.id for specialization in specialization_results})
        _specialization_skills = list({specialization.skill_name for specialization in specialization_results})

        check_specialization_feedback = []
        if len(_specialization_ids) > 0:
            check_specialization_feedback = list(uow.session.execute(
                """
                SELECT DISTINCT ON (specialization_hash) CAST(specialization_id AS VARCHAR) , liked, rank 
                FROM specialization_feedback
                WHERE candidate_id = :candidate_id AND specialization_id IN :specialization_ids
                """, dict(candidate_id=candidate_id, specialization_ids=_specialization_ids)
            ))
        _specialization_feedback = {feedback.specialization_id: {'liked': feedback.liked, 'rank': feedback.rank}
                                    for feedback in check_specialization_feedback}
        skills_list = EntityService.get_all_skill_names_by_candidate_id(candidate_id, uow)
        skills_trends = fetch_skill_trends(_specialization_skills, ds_services)
        specializations = dict()
        primary_skills = {}
        for specialization in specialization_results:
            skill_match = False
            skill_name = str(specialization.skill_name).strip()
            if specialization['skill_name'].lower() in skills_list:
                skill_match = True
            skill_trend = True if skill_name in skills_trends and skills_trends[skill_name] else False
            if specialization['id'] not in specializations.keys():
                temp = {
                    'feedback': {
                        'action_performed': False,
                        'liked': False
                    },
                    'specialization_id': specialization['id'],
                    'candidate_id': specialization['candidate_id'],
                    'specialization_name': specialization['specialization_name'],
                    'specialization_reason': specialization['specialization_reason'],
                    'specialization_interest': specialization['specialization_interest'],
                    'specialization_skills': [{
                        'skill_name': specialization['skill_name'],
                        'skill_type': specialization['skill_type'],
                        'skill_proficiency': specialization['skill_proficiency'],
                        'skill_match': skill_match,
                        'skill_trend': skill_trend
                    }]
                }

                if specialization['id'] in _specialization_feedback.keys():
                    temp['feedback']['action_performed'] = True
                    temp['feedback']['liked'] = _specialization_feedback[specialization['id']]['liked']

                specializations[specialization['id']] = temp
                if specialization['skill_type'] == 'primary':
                    try:
                        primary_skills[specialization['id']].append(specialization['skill_name'].lower())
                    except KeyError:
                        primary_skills[specialization['id']] = []
                        primary_skills[specialization['id']].append(specialization['skill_name'].lower())
            else:
                skill_match = False
                if specialization['skill_name'].lower() in skills_list:
                    skill_match = True
                specializations[specialization['id']]['specialization_skills'].append(
                    {
                        'skill_name': specialization['skill_name'],
                        'skill_type': specialization['skill_type'],
                        'skill_proficiency': specialization['skill_proficiency'],
                        'skill_match': skill_match,
                        'skill_trend': skill_trend
                    }
                )
                if specialization['skill_type'] == 'primary':
                    try:
                        primary_skills[specialization['id']].append(specialization['skill_name'].lower())
                    except KeyError:
                        primary_skills[specialization['id']] = []
                        primary_skills[specialization['id']].append(specialization['skill_name'].lower())
        specializations_list = list()
        for key, value in specializations.items():
            try:
                matched_count = 0
                specialization_skills_count = len(value['specialization_skills'])
                for spec in value['specialization_skills']:
                    if spec['skill_match'] == True:
                        matched_count += 1
                if matched_count == specialization_skills_count:
                    specializations_list.append(value)
            except KeyError:
                continue
        return specializations_list


def get_profile_completion_by_candidate_id(candidate_id: str, uow: PathfinderSQLUoW, resume_mandatory_check=True,
                                           sec_skill_mandatory_check=True, profile_strength_limit=70):
    with uow:
        # Employee Profile Computation
        profile_results = uow.session.execute(
            "SELECT candidate_id, picture_url, resume_url, update_time FROM candidate WHERE"
            " candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ).first()

        # Employee Skills Computation
        primary_skills = 0
        secondary_skills = 0
        additional_skills = 0
        profile_skill_results = list(uow.session.execute(
            "SELECT skill_type, count(skill_type) as skill_count FROM skill "
            "WHERE candidate_id = :candidate_id GROUP BY skill_type", dict(candidate_id=candidate_id)
        ))

        if len(profile_skill_results) > 0:
            for skill in profile_skill_results:
                if skill.skill_type == 'primary':
                    primary_skills = skill.skill_count
                elif skill.skill_type == 'secondary':
                    secondary_skills = skill.skill_count
                elif skill.skill_type == 'additional':
                    additional_skills = skill.skill_count

        # Preferences Computation
        preference_id = uow.session.execute(
            "SELECT CAST(id AS VARCHAR) AS id FROM preferences WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ).first()

        tables = [
            'account_preferences',
            'function_preferences',
            'grade_preferences',
            'location_preferences',
            'manager_preferences',
            'skill_preferences',
            'role_preferences',
            'title_preferences'
        ]

        """ Below mentioned code will generate query as described here.
        SELECT SUM(total_row) total from (
        SELECT CASE WHEN count(*)>0 THEN 1 ELSE 0 END total_row  FROM account_preferences WHERE preferences_id = {}
            UNION all
        SELECT CASE WHEN count(*)>0 THEN 1 ELSE 0 END total_row  FROM function_preferences WHERE preferences_id = {}
        ) as a
        """
        preferences_count = 0
        if preference_id is not None:
            _query = "SELECT SUM(total_row) total from ( "
            for index, preference in enumerate(tables):
                if index > 0:
                    _query += " UNION ALL "
                _query += "SELECT CASE WHEN count(*)>0 THEN 1 ELSE 0 END total_row FROM {preference} WHERE preferences_id = '{preference_id}'" \
                    .format(preference=preference, preference_id=preference_id.id)
            _query += " ) as a"
            if len(tables) > 0:
                _preference_result = uow.session.execute(_query).first()
                preferences_count = _preference_result.total

        # Project Computation
        project_results = list(uow.session.execute(
            "SELECT project_id, array_length(skills, 1) as skill_count FROM project_candidate WHERE"
            " candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))

        project_count = 0
        project_having_skills_count = 0
        if len(project_results) > 0:
            for project in project_results:
                project_count += 1
                if project['skill_count'] is not None and project['skill_count'] > 0:
                    project_having_skills_count += 1

        # Certification Computation
        certification_results = list(uow.session.execute(
            "SELECT certificate_id, array_length(skills, 1) as skill_count FROM certificate WHERE"
            " candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))

        certificate_count = 0
        certificates_having_skills_count = 0
        if len(certification_results) > 0:
            for certificate in certification_results:
                certificate_count += 1
                if certificate['skill_count'] is not None and certificate['skill_count'] > 0:
                    certificates_having_skills_count += 1

        # Visa Details Check
        visa_result = uow.session.execute(
            "SELECT COUNT(*) as visa_count FROM visa_details WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ).first()

        # Work Experience Check
        work_experience_result = uow.session.execute(
            "SELECT COUNT(*) as work_exp_count FROM work_experience WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ).first()

        # Education Check
        education_result = uow.session.execute(
            "SELECT COUNT(*) as edu_count FROM education WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ).first()

        # Profile Completion Percentage & SmartJob Unlock
        section_completion = {
            'basic_info': False,
            'skills': False,
            'preferences': False,
            'certifications': False,
            'projects': False,
            'visa_details': False,
            'work_experience': False,
            'education': False
        }

        profile_completion = 0
        if profile_results.picture_url is not None:
            profile_completion += 5
        # apply weightage for resume if resume is non-mandatory as well based on tenant specific settings
        if profile_results.resume_url is not None or \
        (not resume_mandatory_check and profile_results.resume_url is None):
            profile_completion += 10
        if primary_skills > 0:
            profile_completion += 10
        if secondary_skills > 0:
            profile_completion += 5
        if additional_skills > 0:
            profile_completion += 5

        if preferences_count > 1:
            profile_completion += 20
        elif preferences_count == 1:
            profile_completion += 10

        # project completion - 10 % and project skill - 5%
        if project_count > 0:
            profile_completion += 10
        if project_having_skills_count > 0:
            profile_completion += 5

        if certificate_count > 0:
            profile_completion += 10
        if certificates_having_skills_count > 0:
            profile_completion += 5

        if work_experience_result.work_exp_count > 0:
            profile_completion += 10

        if education_result.edu_count > 0:
            profile_completion += 10

        if profile_completion > 100:
            profile_completion = 100

        unlock_smart_jobs = False
        if profile_results.picture_url is not None and profile_results.resume_url is not None \
                or (profile_results.picture_url is not None and not resume_mandatory_check and
                    profile_results.resume_url is None):
            section_completion['basic_info'] = True
        if not sec_skill_mandatory_check:
            if primary_skills > 0:
                section_completion['skills'] = True
        else:
            if primary_skills > 0 and secondary_skills > 0:
                section_completion['skills'] = True
        if preferences_count > 0:
            section_completion['preferences'] = True
        if project_count > 0 and project_having_skills_count > 0:
            section_completion['projects'] = True
        if certificate_count > 0:
            section_completion['certifications'] = True
        if visa_result.visa_count > 0:
            section_completion['visa_details'] = True
        if work_experience_result.work_exp_count > 0:
            section_completion['work_experience'] = True
        if education_result.edu_count > 0:
            section_completion['education'] = True

        if (profile_results.resume_url is not None or
            (not resume_mandatory_check and profile_results.resume_url is None)) and (
                primary_skills >= 1 and ((secondary_skills >= 1) or not sec_skill_mandatory_check)) and profile_completion >= profile_strength_limit:
            unlock_smart_jobs = True
        today = datetime.date(datetime.today())

        profile_updated = today - datetime.date(profile_results.update_time)
        profile_not_updated = False
        if profile_updated.days > 180:
            profile_not_updated = True
            unlock_smart_jobs = False

        profile_strength = None
        if profile_completion <= 30:
            profile_strength = 'Poor'
        if (profile_completion > 30) and (profile_completion <= 60):
            profile_strength = 'Intermediate'
        if (profile_completion > 60) and (profile_completion <= 75):
            profile_strength = 'Good'
        if (profile_completion > 75) and (profile_completion <= 100):
            profile_strength = 'Excellent'
        uow.session.close()

        last_updated = profile_updated.days
        if last_updated < 0:
            last_updated = 0
        return {
            'profile_completion': profile_completion,
            'profile_strength': profile_strength,
            'unlock_smart_jobs': unlock_smart_jobs,
            'section_completion': section_completion,
            'profile_not_updated_recently': profile_not_updated,
            'last_updated': last_updated,
            'profile_updated_date': profile_results.update_time.strftime('%Y-%m-%d %H:%M:%S')
        }


def get_visa_details_by_candidate_id(candidate_id: str, uow: PathfinderSQLUoW):
    with uow:
        results = list(uow.session.execute(
            "SELECT CAST(id AS VARCHAR) AS id, candidate_id, visa_type, country, to_char(valid_from, 'YYYY-MM-DD')"
            " AS valid_from, to_char(valid_till, 'YYYY-MM-DD') AS valid_till from visa_details WHERE"
            " candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        uow.session.close()
        if len(results) > 0:
            return [dict(r) for r in results]
        else:
            return False


def get_visa_details_by_visa_id(cand_visa_id: str, uow: PathfinderSQLUoW):
    """
    Get candidate visa details based on unique identifier
    """
    with uow:
        results = list(uow.session.execute(
            "SELECT CAST(id AS VARCHAR) AS id, candidate_id, visa_type, country, to_char(valid_from, 'YYYY-MM-DD')"
            " AS valid_from, to_char(valid_till, 'YYYY-MM-DD') AS valid_till from visa_details WHERE"
            " cand_visa_id = :cand_visa_id",
            dict(cand_visa_id=cand_visa_id)
        ))
        uow.session.close()
        if len(results) > 0:
            return [dict(r) for r in results]
        else:
            return False


def get_certificate_details_by_cert_id(cand_cert_id: str, uow: PathfinderSQLUoW):
    """
    Get candidate certificate details based on unique identifier
    """
    with uow:
        results = list(uow.session.execute(
            """SELECT CAST(id AS VARCHAR) AS id, title, certificate_id, skills, 
                    certificate_url, candidate_id, image_url, issued_by, expires, file_name,
                    to_char(valid_from, 'YYYY-MM-DD') AS valid_from, 
                    to_char(valid_to, 'YYYY-MM-DD') AS valid_to 
                    FROM certificate WHERE cand_cert_id = :cand_cert_id""",
                    dict(cand_cert_id=cand_cert_id)
        ))
        uow.session.close()
        if len(results) > 0:
            return [dict(r) for r in results]
        else:
            return False


def get_education_details_by_education_id(cand_education_id: str, uow: PathfinderSQLUoW):
    """
    Get candidate education details based on unique identifier
    """
    with uow:
        results = list(uow.session.execute(
            "SELECT CAST(ed.id AS VARCHAR) AS id, ed.candidate_id, ed.institute, ed.course, to_char(ed.start_date,"
            " 'YYYY-MM-DD') AS start_date, to_char(ed.end_date, 'YYYY-MM-DD') AS end_date,"
            " CAST(ed.location_id AS VARCHAR) as location_id, ed.score, ed.studying from education ed WHERE"
            " ed.cand_education_id = :cand_education_id",
            dict(cand_education_id=cand_education_id)
        ))
        uow.session.close()
        if len(results) > 0:
            return [dict(r) for r in results]
        else:
            return False


def get_project_details_by_project_id(cand_proj_id: str, uow: PathfinderSQLUoW):
    """
    Get candidate project details based on unique identifier
    """
    with uow:
        results = list(uow.session.execute(
            "SELECT CAST(pc.id AS VARCHAR) AS id, pc.candidate_id, pc.project_id, pc.project_name,"
            " to_char(pc.assignment_start_date, 'YYYY-MM-DD')"
            " AS assignment_start_date, to_char(pc.assignment_end_date, 'YYYY-MM-DD') AS assignment_end_date,"
            " pc.is_current_employee, pc.skills, CAST(pc.role_id AS VARCHAR) AS role_id, pc.responsibilities,"
            " pc.parsed_role_name,"
            "CAST(pc.account_id AS VARCHAR) as account_id, pc.allocation_percentage, pc.members FROM "
            " project_candidate pc"
            " WHERE cand_proj_id = :cand_proj_id",
            dict(cand_proj_id=cand_proj_id)
        ))
        uow.session.close()
        if len(results) > 0:
            return [dict(r) for r in results]
        else:
            return False


def get_skills_by_skill_id(cand_skill_id: str, uow: PathfinderSQLUoW):
    """
    Get candidate skill record based on unique identifier
    """
    with uow:
        results = list(uow.session.execute(
            "SELECT CAST(id AS VARCHAR) AS id, name, skill_type, proficiency,"
            "experience_in_years, experience_in_months, last_used_year, last_used_month"
            " FROM skill WHERE cand_skill_id = :cand_skill_id",
            dict(cand_skill_id=cand_skill_id)
        ))
        uow.session.close()
        if len(results) > 0:
            return [dict(r) for r in results]
        else:
            return False


def get_work_experience_by_work_exp_id(cand_work_exp_id: str, uow: PathfinderSQLUoW):
    """
    Get candidate work experience record based on unique identifier
    """
    with uow:
        results = list(uow.session.execute(
            "SELECT CAST(we.id AS VARCHAR) AS id, we.candidate_id, we.title, to_char(we.start_date, 'YYYY-MM-DD')"
            " AS start_date, to_char(we.end_date, 'YYYY-MM-DD') AS end_date,we.company, we.employment_type,"
            " CAST(we.location AS VARCHAR) AS location_id, we.responsibilities,"
            " we.current_working_status from work_experience we WHERE"
            " we.cand_work_exp_id = :cand_work_exp_id",
            dict(cand_work_exp_id=cand_work_exp_id)
        ))
        uow.session.close()
        if len(results) > 0:
            return [dict(r) for r in results]
        else:
            return False


def check_job_interest(candidate_id: str, job_id: str, uow: PathfinderSQLUoW):
    with uow:
        results = uow.session.execute(
            "SELECT count(*) as exp_int_count FROM express_interest WHERE candidate_id = :candidate_id AND job_id = :job_id",
            dict(candidate_id=candidate_id, job_id=job_id)
        ).first()
        if results is not None:
            if results.exp_int_count > 0:
                return False
            else:
                return True
        else:
            return True

def fetch_hm_details(candidate_id: str, job_id: str, uow: PathfinderSQLUoW, hm_info_check:False):
    with uow:
        if hm_info_check:
            hm_metadata = {}
            query = f"""
                select jb.job_id, jb.title, jb.hiring_manager_id, to_char(ex.applied_on, 'YYYY-MM-DD') AS applied_on, 
                cnd.first_name, cnd.last_name, cnd.email, cnd.candidate_id from job jb
                left outer join candidate cnd on jb.hiring_manager_id = cnd.candidate_id
                left outer join express_interest ex on jb.job_id = ex.job_id where jb.job_id = '{job_id}'
                """
            hm_info = uow.session.execute(query).first()
            uow.session.close()
            qry_ = f"""
                    SELECT first_name,last_name,email FROM candidate WHERE candidate_id = '{candidate_id}'
                    """
            candidate_info = uow.session.execute(qry_).first()
            uow.session.close()
            if hm_info is not None:
                hm_metadata["hm_first_name"] = hm_info.first_name
                hm_metadata["hm_last_name"] = hm_info.last_name
                hm_metadata["hm_email"] = hm_info.email
                hm_metadata["title"] = hm_info.title
                hm_metadata["job_id"] = hm_info.job_id
                hm_metadata["applied_on"] = str(hm_info.applied_on)
                hm_metadata["candidate_id"] = hm_info.candidate_id
            if candidate_info is not None:
                hm_metadata["first_name"] = candidate_info.first_name
                hm_metadata["last_name"] = candidate_info.last_name
                hm_metadata["candidate_email"] = candidate_info.email
            return {'response': True, 'results': hm_metadata}


def manage_job_id_tenant_specific_for_ds(results : list, reverse : bool = False, rules_engine : bool = False):
    replace = False
    tenants = app.config['ETC'].get('tenants_require_job_id_change', []) if app.config['APP_MODE'] != 'dev' \
        else eval(app.config['ETC'].get('tenants_require_job_id_change', []))
    if reqparse.request.headers.get('TENANT-ID') in tenants:
        replace = True
    if replace:
        if reverse:
            from_ = "-"
            to_ = "/"
            df = pd.DataFrame(results)
            df['job_id'] = df['job_id'].str.replace(from_, to_)
            df['job_id'] = df['job_id'].str.replace("//", "-/") #This is a temporary fix for HCL because of DS demand id format
            return list(df[['job_id','rank']].T.to_dict().values())
            #return [{'job_id': job['job_id'].replace(from_, to_), 'rank': job['rank']} for job in results]
        else:
            from_ = "/"
            to_ = "-"
            #return [job['job_id'].replace(from_, to_) for job in results]
            df = pd.DataFrame(results)
            if rules_engine:
                df = df[df["can_apply"] == True]
            df['job_id'] = df['job_id'].str.replace(from_, to_)
            return list(df['job_id'].values)
    else:
        if reverse:
            return results
        else:
            df = pd.DataFrame(results)
            if rules_engine:
                df = df[df["can_apply"] == True]
            return list(df['job_id'].values)
            #OR
            #return [job['job_id'] for job in results]


def get_job_recommendations(candidate_id: str, pg_no: int, ds_services: DSController, uow: PathfinderSQLUoW,
                            rules_services: RulesController):
    check_profile_completion = get_profile_completion_by_candidate_id(candidate_id, uow)
    with uow:
        check_applied_jobs = list(uow.session.execute(
            "SELECT job_id FROM applications WHERE candidate_id = :candidate_id AND application_status = 'applied'",
            dict(candidate_id=candidate_id)
        ))
        applied_jobs = []
        if len(check_applied_jobs) > 0:
            applied_jobs = [job.job_id for job in check_applied_jobs]

        _job_feedbacks = list(uow.session.execute(
            """ SELECT DISTINCT ON (job_id) job_id, preferred, rating 
                FROM job_feedback WHERE candidate_id = :candidate_id """,
            dict(candidate_id=candidate_id)
        ))
        job_feedback = dict()
        if len(_job_feedbacks) > 0:
            for feedback in _job_feedbacks:
                job_feedback[feedback.job_id] = {'preferred': feedback.preferred, 'rating': feedback.rating}

        check_interested_jobs = list(uow.session.execute(
            "SELECT job_id FROM express_interest WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        interested_jobs = []
        if len(check_interested_jobs) > 0:
            interested_jobs = [int_job.job_id for int_job in check_interested_jobs]

        fetch_bookmark = list(uow.session.execute(
            "SELECT CAST(id AS VARCHAR) AS bookmark_id, job_id from bookmark where candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        bookmarked_jobs = {}
        if len(fetch_bookmark) > 0:
            for bookmark in fetch_bookmark:
                bookmarked_jobs[str(bookmark[1])] = {'bookmarked': True, 'bookmark_id': bookmark[0]}

        skills_list = []
        fetch_candidate_skills = list(uow.session.execute(
            "SELECT name FROM skill WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        if len(fetch_candidate_skills) > 0:
            for skill in fetch_candidate_skills:
                skills_list.append(skill.name)

        # Preferences Fetch
        role_list = []
        grade_list = []
        location_list = []
        skills_pref_list = []
        account_list = []
        manager_list = []
        titles_list = []
        if check_profile_completion['unlock_smart_jobs']:
            fetch_preferences = uow.session.execute(
                "SELECT CAST(id AS VARCHAR) AS preferences_id FROM preferences WHERE candidate_id = :candidate_id",
                dict(candidate_id=candidate_id)
            ).first()
            if fetch_preferences is not None:
                fetch_role_preference = list(uow.session.execute(
                    "SELECT CAST(role_id AS VARCHAR) AS role_id FROM role_preferences WHERE preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))
                if len(fetch_role_preference) > 0:
                    for role in fetch_role_preference:
                        role_list.append(role.role_id)

                fetch_grade_preference = list(uow.session.execute(
                    "SELECT CAST(grade_id AS VARCHAR) AS grade_id FROM grade_preferences WHERE"
                    " preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))
                if len(fetch_grade_preference) > 0:
                    for grade in fetch_grade_preference:
                        grade_list.append(grade.grade_id)

                fetch_location_preference = list(uow.session.execute(
                    "SELECT CAST(location_id AS VARCHAR) AS location_id FROM location_preferences WHERE"
                    " preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))
                if len(fetch_location_preference) > 0:
                    for location in fetch_location_preference:
                        location_list.append(location.location_id)

                fetch_skill_preference = list(uow.session.execute(
                    "SELECT skill_name FROM skill_preferences WHERE preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))
                if len(fetch_skill_preference) > 0:
                    for skill in fetch_skill_preference:
                        skills_pref_list.append(skill.skill_name)

                fetch_account_preference = list(uow.session.execute(
                    "SELECT CAST(account_id AS VARCHAR) AS account_id FROM account_preferences"
                    " WHERE preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))

                if len(fetch_account_preference) > 0:
                    for account in fetch_account_preference:
                        account_list.append(account.account_id)

                fetch_manager_preference = list(uow.session.execute(
                    "SELECT CAST(manager_id AS VARCHAR) AS manager_id FROM manager_preferences"
                    " WHERE preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))

                if len(fetch_manager_preference) > 0:
                    for manager in fetch_manager_preference:
                        manager_list.append(manager.manager_id)

                fetch_title_preferences = list(uow.session.execute(
                    "SELECT title FROM title_preferences WHERE preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))
                if len(fetch_title_preferences) > 0:
                    for title in fetch_title_preferences:
                        titles_list.append(str(title.title).strip().lower())

        job_recommendations = {}
        results = []
        jobs = []

        if check_profile_completion['unlock_smart_jobs']:
            jobs_list = list(uow.session.execute(
                "SELECT job_id FROM job LIMIT 500"
            ))
            if len(jobs_list) > 0:
                jobs_list_for_recommendations = [job.job_id for job in jobs_list]
                rules_engine_job_response_list = rules_services.get_filtered_jobs_list_for_recommendation(
                    jobs_list_for_recommendations,
                    candidate_id=candidate_id,
                    results_size=len(jobs_list_for_recommendations),
                    source_fields=[]
                )
                if isinstance(rules_engine_job_response_list, dict) and rules_engine_job_response_list[
                    'response'] is False:
                    return {'response': False, 'message': 'Rules Application Failure'}
                rules_engine_job_response_dict = {}
                for job in rules_engine_job_response_list['results']:
                    if job['can_apply'] is True:
                        rules_engine_job_response_dict[job['job_id']] = {'can_apply': job['can_apply']
                            , 'messages': job['messages']}
                    else:
                        rules_engine_job_response_dict[job['job_id']] = {'can_apply': job['can_apply'],
                                                                         'express_interest': job['express_interest']
                            , 'messages': job['messages']}

                jobs_ids_list_after_rules = manage_job_id_tenant_specific_for_ds(
                                            rules_engine_job_response_list['results'])
                recommendations = ds_services.fetch_job_recommendations(candidate_id, jobs_ids_list_after_rules)
                if recommendations['response'] and recommendations.get('results', False) is not False \
                        and len(recommendations['results']) > 0:
                    recommended_jobs = []
                    recommendations['results'] = manage_job_id_tenant_specific_for_ds(recommendations['results'], True)
                    for recommendation in recommendations['results']:
                        job_recommendations[recommendation['job_id']] = recommendation['rank']
                        recommended_jobs.append("'" + recommendation['job_id'] + "'")
                    if len(applied_jobs) > 0:
                        results = list(uow.session.execute(
                            "SELECT jb.job_id, jb.title as job_title, jb.apply_by, jb.posted_date, loc.city, loc.country,"
                            " acc.account_name, prj.name as project_name, jb.open_positions,"
                            " to_char(jb.start_date, 'YYYY-MM-DD')"
                            " AS start_date, jb.hot_job, jb.primary_skills, jb.secondary_skills,"
                            " CAST(jb.grade_id AS VARCHAR) AS grade_id, CAST(jb.role_id AS VARCHAR) AS role_id,"
                            " CAST(jb.location_id AS VARCHAR) AS location_id, CAST(jb.account_id AS VARCHAR) AS account_id,"
                            " jb.experience_lower, g.grade_code, jb.resource_manager_id FROM job jb"
                            " INNER JOIN location loc ON jb.location_id=loc.id INNER JOIN account acc ON"
                            " jb.account_id=acc.id INNER JOIN project_job prj ON jb.project_id=prj.id INNER JOIN grade g"
                            " ON jb.grade_id=g.id WHERE jb.job_id in ({recommended_jobs})".format(recommended_jobs=
                            ','.join(
                                recommended_jobs)
                            )
                        ))
                    else:
                        results = list(uow.session.execute(
                            "SELECT jb.job_id, jb.title as job_title, jb.apply_by, jb.posted_date, loc.city, loc.country,"
                            " acc.account_name, prj.name as project_name, jb.open_positions,"
                            " to_char(jb.start_date, 'YYYY-MM-DD')"
                            " AS start_date, jb.hot_job, jb.primary_skills, jb.secondary_skills,"
                            " CAST(jb.grade_id AS VARCHAR) AS grade_id, CAST(jb.role_id AS VARCHAR) AS role_id,"
                            " CAST(jb.location_id AS VARCHAR) AS location_id, CAST(jb.account_id AS VARCHAR) AS account_id,"
                            " jb.experience_lower, g.grade_code, jb.resource_manager_id FROM job jb"
                            " INNER JOIN location loc ON jb.location_id=loc.id INNER JOIN account acc ON"
                            " jb.account_id=acc.id INNER JOIN project_job prj ON jb.project_id=prj.id INNER JOIN grade g"
                            " ON jb.grade_id=g.id WHERE jb.job_id in ({recommended_jobs})".format(
                                recommended_jobs=','.join(recommended_jobs)
                            )
                        ))
                    temp_jobs = {}
                    for r in results:
                        temp_job = dict(r)
                        temp_jobs[temp_job['job_id']] = temp_job

                    if pg_no != 1:
                        end = int(pg_no) * 20
                        start = (int(end) - 20) + 1
                    else:
                        end = 20
                        start = int(pg_no) - 1

                    for rec in recommendations['results'][start:end]:
                        try:
                            jobs.append(temp_jobs[rec['job_id']])
                        except KeyError:
                            continue
                    if pg_no is None:
                        pg_no = 0
                else:
                    # This query has been added as fail safe, in case DS Job Recommendations are not available.
                    if len(applied_jobs) > 0:
                        results = list(uow.session.execute(
                            "SELECT jb.job_id, jb.title as job_title, jb.apply_by, jb.posted_date, loc.city, loc.country,"
                            " acc.account_name, prj.name as project_name, jb.open_positions,"
                            " to_char(jb.start_date, 'YYYY-MM-DD')"
                            " AS start_date, jb.hot_job, jb.primary_skills, jb.secondary_skills,"
                            " CAST(jb.grade_id AS VARCHAR) AS grade_id, CAST(jb.role_id AS VARCHAR) AS role_id,"
                            " CAST(jb.location_id AS VARCHAR) AS location_id, CAST(jb.account_id AS VARCHAR) AS account_id,"
                            " jb.experience_lower, g.grade_code, jb.resource_manager_id FROM job jb"
                            " INNER JOIN location loc ON jb.location_id=loc.id INNER JOIN account acc ON"
                            " jb.account_id=acc.id INNER JOIN project_job prj ON jb.project_id=prj.id INNER JOIN grade g"
                            " ON jb.grade_id=g.id LIMIT 20 OFFSET {offset}".format(
                                offset=((int(pg_no) - 1) * 10)
                            )
                        ))
                    else:
                        results = list(uow.session.execute(
                            "SELECT jb.job_id, jb.title as job_title, jb.apply_by, jb.posted_date, loc.city, loc.country,"
                            " acc.account_name, prj.name as project_name, jb.open_positions,"
                            " to_char(jb.start_date, 'YYYY-MM-DD')"
                            " AS start_date, jb.hot_job, jb.primary_skills, jb.secondary_skills,"
                            " CAST(jb.grade_id AS VARCHAR) AS grade_id, CAST(jb.role_id AS VARCHAR) AS role_id,"
                            " CAST(jb.location_id AS VARCHAR) AS location_id, CAST(jb.account_id AS VARCHAR) AS account_id,"
                            " jb.experience_lower, g.grade_code, jb.resource_manager_id FROM job jb"
                            " INNER JOIN location loc ON jb.location_id=loc.id INNER JOIN account acc ON"
                            " jb.account_id=acc.id INNER JOIN project_job prj ON jb.project_id=prj.id INNER JOIN grade g"
                            " ON jb.grade_id=g.id LIMIT 20 OFFSET {offset}".format(
                                offset=((int(pg_no) - 1) * 10)
                            )
                        ))
                    jobs = [dict(r) for r in results]
            else:
                if len(applied_jobs) > 0:
                    results = list(uow.session.execute(
                        "SELECT jb.job_id, jb.title as job_title, jb.apply_by, jb.posted_date, loc.city, loc.country,"
                        " acc.account_name, prj.name as project_name, jb.open_positions,"
                        " to_char(jb.start_date, 'YYYY-MM-DD')"
                        " AS start_date, jb.hot_job, jb.primary_skills, jb.secondary_skills,"
                        " CAST(jb.grade_id AS VARCHAR) AS grade_id, CAST(jb.role_id AS VARCHAR) AS role_id,"
                        " CAST(jb.location_id AS VARCHAR) AS location_id, CAST(jb.account_id AS VARCHAR) AS account_id,"
                        " jb.experience_lower, g.grade_code, jb.resource_manager_id FROM job jb"
                        " INNER JOIN location loc ON jb.location_id=loc.id INNER JOIN account acc ON"
                        " jb.account_id=acc.id INNER JOIN project_job prj ON jb.project_id=prj.id INNER JOIN grade g"
                        " ON jb.grade_id=g.id LIMIT 20 OFFSET {offset}".format(
                            offset=((int(pg_no) - 1) * 10)
                        )
                    ))
                else:
                    results = list(uow.session.execute(
                        "SELECT jb.job_id, jb.title as job_title, jb.apply_by, jb.posted_date, loc.city, loc.country,"
                        " acc.account_name, prj.name as project_name, jb.open_positions,"
                        " to_char(jb.start_date, 'YYYY-MM-DD')"
                        " AS start_date, jb.hot_job, jb.primary_skills, jb.secondary_skills,"
                        " CAST(jb.grade_id AS VARCHAR) AS grade_id, CAST(jb.role_id AS VARCHAR) AS role_id,"
                        " CAST(jb.location_id AS VARCHAR) AS location_id, CAST(jb.account_id AS VARCHAR) AS account_id,"
                        " jb.experience_lower, g.grade_code, jb.resource_manager_id FROM job jb"
                        " INNER JOIN location loc ON jb.location_id=loc.id INNER JOIN account acc ON"
                        " jb.account_id=acc.id INNER JOIN project_job prj ON jb.project_id=prj.id INNER JOIN grade g"
                        " ON jb.grade_id=g.id LIMIT 20 OFFSET {offset}".format(
                            offset=((int(pg_no) - 1) * 10)
                        )
                    ))
                jobs = [dict(r) for r in results]
        else:
            if len(applied_jobs) > 0:
                results = list(uow.session.execute(
                    "SELECT jb.job_id, jb.title as job_title, jb.apply_by, jb.posted_date, loc.city, loc.country,"
                    " acc.account_name, prj.name as project_name, jb.open_positions,"
                    " to_char(jb.start_date, 'YYYY-MM-DD')"
                    " AS start_date, jb.hot_job, jb.primary_skills, jb.secondary_skills,"
                    " CAST(jb.grade_id AS VARCHAR) AS grade_id, CAST(jb.role_id AS VARCHAR) AS role_id,"
                    " CAST(jb.location_id AS VARCHAR) AS location_id, CAST(jb.account_id AS VARCHAR) AS account_id,"
                    " jb.experience_lower, g.grade_code, jb.resource_manager_id FROM job jb"
                    " INNER JOIN location loc ON jb.location_id=loc.id INNER JOIN account acc ON"
                    " jb.account_id=acc.id INNER JOIN project_job prj ON jb.project_id=prj.id INNER JOIN grade g"
                    " ON jb.grade_id=g.id LIMIT 20 OFFSET {offset}".format(
                        offset=((int(pg_no) - 1) * 10)
                    )
                ))
                jobs = [dict(r) for r in results]
            else:
                results = list(uow.session.execute(
                    "SELECT jb.job_id, jb.title as job_title, jb.apply_by, jb.posted_date, loc.city, loc.country,"
                    " acc.account_name, prj.name as project_name, jb.open_positions,"
                    " to_char(jb.start_date, 'YYYY-MM-DD')"
                    " AS start_date, jb.hot_job, jb.primary_skills, jb.secondary_skills,"
                    " CAST(jb.grade_id AS VARCHAR) AS grade_id, CAST(jb.role_id AS VARCHAR) AS role_id,"
                    " CAST(jb.location_id AS VARCHAR) AS location_id, CAST(jb.account_id AS VARCHAR) AS account_id,"
                    " jb.experience_lower, g.grade_code, jb.resource_manager_id FROM job jb"
                    " INNER JOIN location loc ON jb.location_id=loc.id INNER JOIN account acc ON"
                    " jb.account_id=acc.id INNER JOIN project_job prj ON jb.project_id=prj.id INNER JOIN grade g"
                    " ON jb.grade_id=g.id LIMIT 20 OFFSET {offset}".format(
                        offset=((int(pg_no) - 1) * 10)
                    )
                ))
                all_jobs = [dict(r) for r in results]
                jobs_list_for_recommendations = [job['job_id'] for job in all_jobs]
                rules_engine_job_response_list = rules_services.get_filtered_jobs_list_for_recommendation(
                    jobs_list_for_recommendations,
                    candidate_id=candidate_id,
                    results_size=len(jobs_list_for_recommendations),
                    source_fields=[]
                )
                if isinstance(rules_engine_job_response_list, dict) and rules_engine_job_response_list[
                    'response'] is False:
                    return {'response': False, 'message': 'Rules Application Failure'}
                rules_engine_job_response_dict = {}
                for job in rules_engine_job_response_list['results']:
                    if job['can_apply'] is True:
                        rules_engine_job_response_dict[job['job_id']] = {'can_apply': job['can_apply']
                            , 'messages': job['messages']}
                    else:
                        rules_engine_job_response_dict[job['job_id']] = {'can_apply': job['can_apply'],
                                                                         'express_interest': job['express_interest']
                            , 'messages': job['messages']}

                jobs_ids_list_after_rules = [job['job_id'] for job in rules_engine_job_response_list['results']]
                jobs = [job for job in all_jobs if job['job_id'] in jobs_ids_list_after_rules]
        complete_job_results = []
        today = datetime.date(datetime.today())
        for job in jobs:
            temp = {
                'job_id': job['job_id'],
                'card_details': job,
                'job_feedback': {
                    'action_performed': False,
                    'preferred': False
                },
                'smart_jobs_features': {}
            }

            temp['messages'] = rules_engine_job_response_dict[job['job_id']]['messages']
            temp['can_apply'] = rules_engine_job_response_dict[job['job_id']]['can_apply']

            if rules_engine_job_response_dict[job['job_id']].get('express_interest', False) is not False:
                temp['express_interest'] = rules_engine_job_response_dict[job['job_id']]['express_interest']

            applicants = uow.session.execute(
                "SELECT count(job_id) AS applicants_count FROM applications WHERE job_id = :job_id",
                dict(job_id=job['job_id'])
            ).first()
            if applicants is None:
                temp['card_details']['applicants_count'] = 0
            else:
                temp['card_details']['applicants_count'] = applicants.applicants_count

            if job['job_id'] in applied_jobs:
                temp['status'] = 'applied'
            elif job['job_id'] in interested_jobs:
                temp['status'] = 'interested'
            else:
                temp['status'] = 'available'

            if bookmarked_jobs.get(job['job_id'], False) is False:
                temp['card_details']['bookmarked'] = False
                temp['card_details']['bookmark_id'] = None
            else:
                temp['card_details']['bookmarked'] = bookmarked_jobs[str(job['job_id'])]['bookmarked']
                temp['card_details']['bookmark_id'] = bookmarked_jobs[str(job['job_id'])]['bookmark_id']

            if job_feedback.get(job['job_id'], False) is not False:
                if job_feedback[str(job['job_id'])]['preferred'] is False:
                    continue
                temp['job_feedback']['preferred'] = job_feedback[str(job['job_id'])]['preferred']
                temp['job_feedback']['action_performed'] = True

            delta_days = today - temp['card_details']['posted_date']
            temp['card_details']['posted_days'] = str(delta_days.days) + ' Days Ago'
            apply_by_days = temp['card_details']['apply_by'] - today
            temp['card_details']['days_left'] = apply_by_days.days
            if apply_by_days.days <= 0:
                temp['card_details']['days_left'] = 0
            temp['card_details']['posted_date'] = datetime.strftime(temp['card_details']['posted_date'], '%d-%b-%Y')
            del temp['card_details']['apply_by']
            del temp['card_details']['job_id']
            temp['smart_jobs_features'] = {}
            if check_profile_completion['unlock_smart_jobs']:
                preference_match_count = 0
                preferences_match = {
                    'role_preferences': False,
                    'location_preferences': False,
                    'skill_preferences': False,
                    'account_preferences': False,
                    'manager_preferences': False,
                    'title_preferences': False
                }
                if job['role_id'] in role_list:
                    preferences_match['role_preferences'] = True
                    preference_match_count += 1
                if job['location_id'] in location_list:
                    preferences_match['location_preferences'] = True
                    preference_match_count += 1
                for prime_skill in job['primary_skills']:
                    if prime_skill in skills_pref_list:
                        preferences_match['skill_preferences'] = True
                        preference_match_count += 1
                if job['account_id'] in account_list:
                    preferences_match['account_preferences'] = True
                    preference_match_count += 1
                if job['resource_manager_id'] in manager_list:
                    preferences_match['manager_preferences'] = True
                    preference_match_count += 1
                if job['job_title'] is not None:
                    if job['job_title'].strip().lower() in titles_list:
                        preferences_match['title_preferences'] = True
                        preference_match_count += 1
                if len(job_recommendations.values()) > 0:
                    temp['smart_jobs_features']['rank'] = job_recommendations[temp['job_id']]
                    if job_recommendations[temp['job_id']] <= 20 and preference_match_count >= 2:
                        temp['smart_jobs_features']['match'] = 'Strong Match'
                    elif job_recommendations[temp['job_id']] <= 20 and \
                            (preference_match_count > 0 and preference_match_count < 2):
                        temp['smart_jobs_features']['match'] = 'Good Match'
                    else:
                        temp['smart_jobs_features']['match'] = None
                else:
                    temp['smart_jobs_features']['rank'] = 0
                    temp['smart_jobs_features']['match'] = None

                if job['primary_skills'] is None:
                    primary_skills = []
                else:
                    primary_skills = job['primary_skills']
                if job['secondary_skills'] is None:
                    secondary_skills = []
                else:
                    secondary_skills = job['secondary_skills']
                primary_combined_skills_list = skills_list + primary_skills
                counter = Counter(primary_combined_skills_list)
                matched_count = 0
                for key, value in counter.items():
                    if value > 1:
                        matched_count += 1
                secondary_combined_skills_list = skills_list + secondary_skills
                counter = Counter(secondary_combined_skills_list)
                for key, value in counter.items():
                    if value > 1:
                        matched_count += 1
                temp['smart_jobs_features']['count_of_matching_skills'] = matched_count
                temp['smart_jobs_features']['hot_job'] = temp['card_details']['hot_job']
                if delta_days.days < 15:
                    temp['smart_jobs_features']['new_job'] = True
                else:
                    temp['smart_jobs_features']['new_job'] = False
                temp['smart_jobs_features']['preferences_match'] = preferences_match
            try:
                # exception handling in case any key is not present in the dict
                del temp['card_details']['hot_job']
                del temp['card_details']['primary_skills']
                del temp['card_details']['secondary_skills']
                del temp['card_details']['grade_id']
                del temp['card_details']['role_id']
                del temp['card_details']['location_id']
                del temp['card_details']['account_id']
                del temp['card_details']['resource_manager_id']
            except Exception as e:
                pass
            complete_job_results.append(temp)
        if check_profile_completion['unlock_smart_jobs']:
            complete_job_results.sort(key=lambda e: e['smart_jobs_features']['rank'])
        else:
            complete_job_results.sort(
                key=lambda e: datetime.strptime(e['card_details']['posted_date'], '%d-%b-%Y'), reverse=True
            )
        uow.session.close()
        return {
            'smart_jobs': check_profile_completion['unlock_smart_jobs'],
            'total_results_count': len(complete_job_results),
            'results': complete_job_results
        }


def get_bookmarks(candidate_id: str, uow: PathfinderSQLUoW, rules_services: RulesController, tenant_id: str):
    tenant_access_control = TenantAccessController(tenant_id)
    profile_strength_limit = tenant_access_control.get_profile_completion_param()
    resume_mandatory_check = tenant_access_control.get_resume_mandate_param()
    sec_skill_mandatory_check = tenant_access_control.get_sec_skill_mandate_param()
    check_profile_completion = get_profile_completion_by_candidate_id(candidate_id, uow, resume_mandatory_check,
                                                                      sec_skill_mandatory_check, profile_strength_limit)
    with uow:
        check_applied_jobs = list(uow.session.execute(
            "SELECT job_id FROM applications WHERE candidate_id = :candidate_id AND application_status = 'applied'"
            " UNION "
            "SELECT job_id FROM candidate_application_custom WHERE candidate_id= :candidate_id AND application_status = 'approval_pending'",
            dict(candidate_id=candidate_id)
        ))
        applied_jobs = []
        if len(check_applied_jobs) > 0:
            applied_jobs = [job.job_id for job in check_applied_jobs]

        check_interested_jobs = list(uow.session.execute(
            "SELECT job_id FROM express_interest WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        interested_jobs = []
        if len(check_interested_jobs) > 0:
            interested_jobs = [int_job.job_id for int_job in check_interested_jobs]

        fetch_bookmark = list(uow.session.execute(
            "SELECT CAST(id AS VARCHAR) AS id, job_id, update_time from bookmark where candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        bookmark_list = []
        update_time_list = {}
        if len(fetch_bookmark) > 0:
            for bookmark in fetch_bookmark:
                if bookmark[1] in applied_jobs:
                    continue
                if bookmark[1] in interested_jobs:
                    continue
                bookmark_list.append(bookmark[1])
                update_time_list[bookmark[1]] = {
                    'update_time': datetime.strftime(bookmark[2], '%d-%b-%Y'),
                    'bookmark_id': bookmark[0]
                }
            skills_list = []
            fetch_candidate_skills = list(uow.session.execute(
                "SELECT TRIM(LOWER(name)) as name FROM skill WHERE candidate_id = :candidate_id",
                dict(candidate_id=candidate_id)
            ))
            if len(fetch_candidate_skills) > 0:
                for skill in fetch_candidate_skills:
                    skills_list.append(skill.name)

            # Preferences Fetch
            role_list = []
            grade_list = []
            location_list = []
            skills_pref_list = []
            account_list = []
            manager_list = []
            titles_list = []
            if check_profile_completion['unlock_smart_jobs']:
                fetch_preferences = uow.session.execute(
                    "SELECT CAST(id AS VARCHAR) AS preferences_id FROM preferences WHERE candidate_id = :candidate_id",
                    dict(candidate_id=candidate_id)
                ).first()
                if fetch_preferences is not None:
                    fetch_role_preference = list(uow.session.execute(
                        "SELECT CAST(role_id AS VARCHAR) AS role_id FROM role_preferences WHERE preferences_id = :pref_id",
                        dict(pref_id=fetch_preferences.preferences_id)
                    ))
                    if len(fetch_role_preference) > 0:
                        for role in fetch_role_preference:
                            role_list.append(role.role_id)

                    fetch_grade_preference = list(uow.session.execute(
                        "SELECT CAST(grade_id AS VARCHAR) AS grade_id FROM grade_preferences WHERE"
                        " preferences_id = :pref_id",
                        dict(pref_id=fetch_preferences.preferences_id)
                    ))
                    if len(fetch_grade_preference) > 0:
                        for grade in fetch_grade_preference:
                            grade_list.append(grade.grade_id)

                    fetch_location_preference = list(uow.session.execute(
                        "SELECT CAST(location_id AS VARCHAR) AS location_id FROM location_preferences WHERE"
                        " preferences_id = :pref_id",
                        dict(pref_id=fetch_preferences.preferences_id)
                    ))
                    if len(fetch_location_preference) > 0:
                        for location in fetch_location_preference:
                            location_list.append(location.location_id)

                    fetch_skill_preference = list(uow.session.execute(
                        "SELECT skill_name FROM skill_preferences WHERE preferences_id = :pref_id",
                        dict(pref_id=fetch_preferences.preferences_id)
                    ))
                    if len(fetch_skill_preference) > 0:
                        for skill in fetch_skill_preference:
                            skills_pref_list.append(skill.skill_name)

                    fetch_account_preference = list(uow.session.execute(
                        "SELECT CAST(account_id AS VARCHAR) AS account_id FROM account_preferences"
                        " WHERE preferences_id = :pref_id",
                        dict(pref_id=fetch_preferences.preferences_id)
                    ))

                    if len(fetch_account_preference) > 0:
                        for account in fetch_account_preference:
                            account_list.append(account.account_id)

                    fetch_manager_preference = list(uow.session.execute(
                        "SELECT CAST(manager_id AS VARCHAR) AS manager_id FROM manager_preferences"
                        " WHERE preferences_id = :pref_id",
                        dict(pref_id=fetch_preferences.preferences_id)
                    ))

                    if len(fetch_manager_preference) > 0:
                        for manager in fetch_manager_preference:
                            manager_list.append(manager.manager_id)

                    fetch_title_preferences = list(uow.session.execute(
                        "SELECT title FROM title_preferences WHERE preferences_id = :pref_id",
                        dict(pref_id=fetch_preferences.preferences_id)
                    ))
                    if len(fetch_title_preferences) > 0:
                        for title in fetch_title_preferences:
                            titles_list.append(str(title.title).strip().lower())

            results = list(uow.session.execute(
                "SELECT jb.job_id, jb.title as job_title, jb.apply_by," \
                " jb.posted_date, loc.city, loc.country, jb.hot_job, jb.primary_skills, jb.secondary_skills, jb.additional_skills," \
                " CAST(jb.grade_id AS VARCHAR) AS grade_id, CAST(jb.role_id AS VARCHAR) AS role_id," \
                " CAST(jb.location_id AS VARCHAR) AS location_id, CAST(jb.account_id AS VARCHAR) AS account_id," \
                " acc.account_name, prj.name as project_name, jb.open_positions," \
                " to_char(jb.start_date, 'YYYY-MM-DD') AS start_date, jb.experience_lower," \
                " g.grade_code, jb.resource_manager_id FROM job jb" \
                " Left Outer JOIN location loc ON jb.location_id=loc.id Left Outer JOIN account acc ON" \
                " jb.account_id=acc.id Left Outer JOIN project_job prj ON jb.project_id=prj.id Left Outer JOIN grade g" \
                " ON jb.grade_id=g.id WHERE job_id IN :bookmark_list", dict(bookmark_list=tuple(bookmark_list))
            ))
            uow.session.close()
            jobs = [dict(r) for r in results]
            #job_ids = tuple([job['job_id'] for job in jobs])
            jobs_list_for_recommendations = [job['job_id'] for job in jobs]
            rules_engine_job_response_list = rules_services.get_filtered_jobs_list_for_recommendation(
                jobs_list_for_recommendations,
                candidate_id=candidate_id,
                results_size=len(jobs_list_for_recommendations),
                source_fields=[],
                tenant_id=tenant_id
            )
            if isinstance(rules_engine_job_response_list, dict) and rules_engine_job_response_list[
                'response'] is False:
                return {'response': False, 'message': 'Rules Application Failure'}

            rules_engine_job_response_dict = {}
            for job in rules_engine_job_response_list['results']:
                if job['can_apply'] is True:
                    rules_engine_job_response_dict[job['job_id']] = {'can_apply': job['can_apply']
                        , 'messages': job['messages']}
                else:
                    rules_engine_job_response_dict[job['job_id']] = {'can_apply': job['can_apply'],
                                                                     'express_interest': True
                        , 'messages': job['messages']}

            job_ids = tuple([job['job_id'] for job in rules_engine_job_response_list['results']])

            _job_feedback = []
            if len(job_ids) > 0:
                _job_feedback = list(uow.session.execute(
                    """SELECT job_id, preferred FROM job_feedback WHERE job_id IN :job_ids AND 
                    candidate_id = :candidate_id""", dict(job_ids=job_ids, candidate_id=candidate_id)
                ))
                uow.session.close()
            job_feedback = {job.job_id: job.preferred for job in _job_feedback}
            complete_job_results = []
            today = datetime.date(datetime.today())
            for job in jobs:
                temp = {
                    'job_id': job['job_id'],
                    'card_details': job,
                    'job_feedback': {
                        'action_performed': False,
                        'preferred': False
                    },
                    'smart_jobs_features': {}
                }
                if job['job_id'] in job_feedback:
                    # @[ PF-1636 ] : 'Bookmarked Jobs' tab should show all bookmarks irrespective of user liked or disliked the job.
                    #if job_feedback[job['job_id']] is False:
                    #    continue
                    temp['job_feedback']['action_performed'] = True
                    temp['job_feedback']['preferred'] = job_feedback[job['job_id']]
                temp['can_apply'] = rules_engine_job_response_dict[job['job_id']]['can_apply']
                temp['messages'] = rules_engine_job_response_dict[job['job_id']]['messages']

                applicants = uow.session.execute(
                    "SELECT count(job_id) AS applicants_count FROM applications WHERE job_id = :job_id",
                    dict(job_id=job['job_id'])
                ).first()
                uow.session.close()
                if applicants is None:
                    temp['card_details']['applicants_count'] = 0
                else:
                    temp['card_details']['applicants_count'] = applicants.applicants_count

                pending_approval_jobs = []
                pending_approval_jobs = list(uow.session.execute(
                    "SELECT job_id FROM candidate_application_custom WHERE candidate_id = :candidate_id AND application_status = 'approval_pending'",
                    dict(candidate_id=candidate_id)
                ))
                uow.session.close()
                pending_approval_jobs = [job[0] for job in pending_approval_jobs]

                approval_rejected_jobs = []
                approval_rejected_jobs = list(uow.session.execute(
                    "SELECT job_id FROM candidate_application_custom WHERE candidate_id = :candidate_id AND application_status = 'rejected'",
                    dict(candidate_id=candidate_id)
                ))
                uow.session.close()
                approval_rejected_jobs = [job[0] for job in approval_rejected_jobs]

                inactive_jobs_fetch = uow.session.execute(
                "SELECT job_id, end_date, demand_status FROM job WHERE job_id = :job_id",
                dict(job_id=job['job_id'])
                ).first()
                uow.session.close()
                current_date = date.today()
                job_end_date = inactive_jobs_fetch['end_date']

                if job['job_id'] in applied_jobs:
                    temp['status'] = 'applied'
                elif job['job_id'] in interested_jobs:
                    temp['status'] = 'interested'
                elif job['job_id'] in pending_approval_jobs:
                    temp['status'] = 'Approval Pending'
                    temp['can_apply'] = False
                elif job['job_id'] in approval_rejected_jobs:
                    temp['status'] = 'Approval Rejected'
                    temp['can_apply'] = False
                else:
                    temp['status'] = 'available'

                if current_date > job_end_date:
                    temp['status'] = 'expired'
                    temp['can_apply'] = False
                else:
                    if inactive_jobs_fetch['demand_status'] == 'close' or inactive_jobs_fetch['demand_status'] == 'cancelled':
                        temp['status'] = 'inactive'
                        temp['can_apply'] = False

                temp['card_details']['bookmarked_on'] = update_time_list[job['job_id']]['update_time']
                temp['card_details']['bookmark_id'] = update_time_list[job['job_id']]['bookmark_id']
                delta_days = today - temp['card_details']['posted_date'] if temp['card_details']['posted_date'] else None
                temp['card_details']['posted_days'] = str(delta_days.days) + 'Days Ago' if delta_days else None
                apply_by_days = temp['card_details']['apply_by'] - today if temp['card_details']['apply_by'] else None
                temp['card_details']['days_left'] = apply_by_days.days if apply_by_days else None
                temp['card_details']['posted_date'] = datetime.strftime(temp['card_details']['posted_date'], '%d-%b-%Y') if temp['card_details']['posted_date'] else None
                del temp['card_details']['apply_by']
                del temp['card_details']['job_id']
                temp['smart_jobs_features'] = {}
                if check_profile_completion['unlock_smart_jobs']:
                    preferences_match = {
                        'role_preferences': False,
                        'location_preferences': False,
                        'skill_preferences': False,
                        'account_preferences': False,
                        'manager_preferences': False,
                        'title_preferences': False
                    }
                    if job['role_id'] in role_list:
                        preferences_match['role_preferences'] = True
                    if job['location_id'] in location_list:
                        preferences_match['location_preferences'] = True
                    for prime_skill in job['primary_skills']:
                        if prime_skill in skills_pref_list:
                            preferences_match['skill_preferences'] = True
                    if job['account_id'] in account_list:
                        preferences_match['account_preferences'] = True
                    if job['resource_manager_id'] in manager_list:
                        preferences_match['manager_preferences'] = True
                    if job['job_title'] is not None:
                        if job['job_title'].lower() in titles_list:
                            preferences_match['title_preferences'] = True

                    primary_skills = [p_skill.lower().strip() for p_skill in job['primary_skills']]
                    secondary_skills = [s_skill.lower().strip() for s_skill in job['secondary_skills']]
                    if job['additional_skills'] is None:
                        additional_skills = []
                    else:
                        additional_skills = str(job['additional_skills']).replace("{","").replace("}","").replace("\"",'').split(",")
                    combined_job_skills = set(primary_skills + secondary_skills + additional_skills)
                    combined_skills_list = skills_list + list(combined_job_skills)
                    counter = Counter(combined_skills_list)
                    matched_count = 0
                    for key, value in counter.items():
                        if value > 1:
                            matched_count += 1
                    cmb_job_skills = list(combined_job_skills)
                    temp['smart_jobs_features']['count_of_total_skills'] = len(cmb_job_skills)
                    temp['smart_jobs_features']['count_of_matching_skills'] = matched_count
                    temp['smart_jobs_features']['hot_job'] = temp['card_details']['hot_job']
                    if delta_days.days < 15:
                        temp['smart_jobs_features']['new_job'] = True
                    else:
                        temp['smart_jobs_features']['new_job'] = False
                    temp['smart_jobs_features']['preferences_match'] = preferences_match
                try:
                # exception handling in case any key is not present in the dict
                    del temp['card_details']['hot_job']
                    del temp['card_details']['primary_skills']
                    del temp['card_details']['secondary_skills']
                    del temp['card_details']['grade_id']
                    del temp['card_details']['role_id']
                    del temp['card_details']['location_id']
                    del temp['card_details']['account_id']
                    del temp['card_details']['resource_manager_id']
                except Exception as e:
                    pass
                complete_job_results.append(temp)
            uow.session.close()
            complete_job_results = sorted(
                complete_job_results,
                key=lambda job: (
                    job['card_details']['bookmarked_on'] is not None,
                    datetime.strptime(job['card_details']['bookmarked_on'], '%d-%b-%Y')
                ),
                reverse=True
            )
            return {
                'smart_jobs': check_profile_completion['unlock_smart_jobs'],
                'total_results_count': len(complete_job_results),
                'results': complete_job_results
            }
        return False


def get_bookmark(candidate_id: str, job_id: str, uow: PathfinderSQLUoW):
    with uow:
        result = uow.session.execute(
            """SELECT CAST(id AS VARCHAR) AS bookmark_id FROM bookmark WHERE candidate_id = :candidate_id 
            AND job_id = :job_id""", dict(candidate_id=candidate_id, job_id=job_id)
        ).first()
        uow.session.close()
        if result is None:
            return False, None
        return True, result.bookmark_id


def check_bookmark(candidate_id: str, job_id: str, uow: PathfinderSQLUoW):
    with uow:
        result = uow.session.execute(
            "SELECT count(*) as bk_count FROM bookmark WHERE candidate_id = :candidate_id AND job_id = :job_id",
            dict(candidate_id=candidate_id, job_id=job_id)
        ).first()
        uow.session.close()
        if result is not None:
            if result.bk_count > 0:
                return False
            else:
                return True
        else:
            return True


def get_smart_job_filters(candidate_id: str, app_id: str, uow: PathfinderSQLUoW, tenant_id: str):
    tenant_access_control = TenantAccessController(tenant_id)
    resume_mandatory_check = tenant_access_control.get_resume_mandate_param()
    sec_skill_mandatory_check = tenant_access_control.get_sec_skill_mandate_param()
    profile_strength_limit = tenant_access_control.get_profile_completion_param()
    check_profile_completion = get_profile_completion_by_candidate_id(candidate_id, uow, resume_mandatory_check,
                                                                      sec_skill_mandatory_check, profile_strength_limit)
    with uow:
        if check_profile_completion['unlock_smart_jobs']:
            fetch_filters = list(uow.session.execute(
                "SELECT filter_id, display_name, filter_type, filter_category, values, api, api_method, master_table,"
                " allow_past_dates, allow_future_dates FROM pf_filters WHERE app_id = :app_id",
                dict(app_id=app_id)
            ))
        else:
            fetch_filters = list(uow.session.execute(
                "SELECT filter_id, display_name, filter_type, filter_category, values, api, api_method, master_table,"
                " allow_past_dates, allow_future_dates FROM pf_filters WHERE app_id = :app_id AND"
                " filter_category NOT IN ('smart_job_sorting_options', 'smart_job_filters')",
                dict(app_id=app_id)
            ))
        filters = [dict(r) for r in fetch_filters]
        uow.session.close()
        return filters


def get_job_description_by_job_id(job_id: str, uow: PathfinderSQLUoW):
    with uow:
        results = uow.session.execute(
            "SELECT job_description FROM job WHERE job_id = :job_id",
            dict(job_id=job_id)
        ).first()
        description = "<ul>"
        stemmer = Stemmer('english')
        summarizer = Summarizer(stemmer)
        summarizer.stop_words = get_stop_words('english')
        try:
            parser = PlaintextParser.from_string(results.job_description, tokenizer=Tokenizer('english'))
            summary = []
            for sentence in summarizer(parser.document, 15):
                summary.append("<li>" + str(sentence) + "</li>")
            summary = "<br/>".join(summary)
            nfc_form = unicodedata.normalize('NFC', summary)
            summary = nfc_form.encode('ASCII', 'ignore').decode('ASCII')
            description = description + summary + "</ul>"
        except:
            description = results.job_description
        if results is None:
            return False
        uow.session.close()
        return description


def get_job_summary_by_job_id(job_id: str, uow: PathfinderSQLUoW, tenant_id):
    with uow:
        tenant_access_control = TenantAccessController(tenant_id)
        group_sbu_check = tenant_access_control.get_group_sbu_param()
        if group_sbu_check:
            qry_ = f"""
                    select jbc.job_id,jbc.grp_sbu_id, jbc.designation, gs.group_sbu_name from job_custom jbc
                    JOIN group_sbu gs ON jbc.grp_sbu_id = gs.group_sbu_id
                    where job_id = '{job_id}'
                    """
            job_custom_result = uow.session.execute(qry_).first()
            if job_custom_result.group_sbu_name:
                qry_ = f"""
                    SELECT f.function_name as job_function, g.grade_code as job_grade, sg.sub_grade_code,r.role_name, bu.name as vertical,
                    d.domain_name, p.practice_name, jb.education_qualification, jb.job_id as job_code, jb.end_date,
                    jb.experience_lower, jb.title, jb.experience_upper, jb.shift, jb.posted_date, jb.apply_by , jb.start_date
                    FROM job jb
                    LEFT JOIN function f ON jb.function_id = f.id
                    LEFT JOIN grade g ON jb.grade_id=g.id
                    LEFT JOIN role r ON jb.role_id=r.id
                    LEFT JOIN business_unit bu ON jb.bu_id=bu.id
                    LEFT JOIN domain d ON jb.domain_id=d.id
                    LEFT JOIN practice p ON jb.practice_id=p.id
                    LEFT JOIN sub_grade sg ON jb.sub_grade_id=sg.id WHERE jb.job_id = '{job_id}'
                    """
                results = uow.session.execute(qry_).first()
                if results is None:
                    return False
                return {
                    'response': 'success',
                    'job_function': results.job_function if results.job_function else None,
                    'role_name': job_custom_result.designation if job_custom_result.designation else None,
                    'practice_name': results.practice_name if results.practice_name else None,
                    'vertical': results.vertical if results.vertical else None,
                    'education_qualification': results.education_qualification if results.education_qualification else None,
                    'job_code': results.job_code if results.job_code else None,
                    'job_grade': results.job_grade if results.job_grade else None,
                    'job_sub_grade': results.sub_grade_code if results.sub_grade_code else None,
                    'experience_upper': results.experience_upper if results.experience_upper else None,
                    'experience_lower': results.experience_lower if results.experience_lower else None,
                    'shift': results.shift if results.shift else None,
                    'domain': results.domain_name if results.domain_name else None,
                    'posted_date': datetime.strftime(results.posted_date, '%d-%b-%Y') if results.posted_date else None,
                    'apply_by': datetime.strftime(results.apply_by, '%d-%b-%Y') if results.apply_by else None,
                    'start_date': datetime.strftime(results.start_date, '%d-%b-%Y') if results.start_date else None,
                    'end_date': datetime.strftime(results.end_date, '%d-%b-%Y') if results.end_date else None,
                    'job_title': results.title if results.title else None,
                    'group_sbu': job_custom_result.group_sbu_name if job_custom_result.group_sbu_name else None
                }
        else:
            results = uow.session.execute(
                """SELECT f.function_name as job_function, g.grade_code as job_grade, sg.sub_grade_code,r.role_name, bu.name as vertical,
                    d.domain_name,p.practice_name, jb.education_qualification, jb.job_id as job_code, jb.end_date,
                    jb.experience_lower, jb.title, jb.experience_upper, jb.shift, jb.posted_date, jb.apply_by , jb.start_date
                FROM job jb
                    LEFT JOIN function f ON jb.function_id = f.id
                    LEFT JOIN grade g ON jb.grade_id=g.id
                    LEFT JOIN role r ON jb.role_id=r.id
                    LEFT JOIN business_unit bu ON jb.bu_id=bu.id
                    LEFT JOIN domain d ON jb.domain_id=d.id
                    LEFT JOIN sub_grade sg ON jb.sub_grade_id=sg.id
                    LEFT JOIN practice p ON jb.practice_id=p.id
                    WHERE job_id =:job_id""", dict(job_id=job_id)).first()
            if results is None:
                return False

            return {
                'response': 'success',
                'job_function': results.job_function if results.job_function else None,
                'role_name': results.role_name if results.role_name else None,
                'practice_name': results.practice_name if results.practice_name else None,
                'vertical': results.vertical if results.vertical else None,
                'education_qualification': results.education_qualification if results.education_qualification else None,
                'job_code': results.job_code if results.job_code else None,
                'job_grade': results.job_grade if results.job_grade else None,
                'job_sub_grade': results.sub_grade_code if results.sub_grade_code else None,
                'experience_upper': results.experience_upper if results.experience_upper else None,
                'experience_lower': results.experience_lower if results.experience_lower else None,
                'shift': results.shift if results.shift else None,
                'domain': results.domain_name if results.domain_name else None,
                'posted_date': datetime.strftime(results.posted_date, '%d-%b-%Y') if results.posted_date else None,
                'apply_by': datetime.strftime(results.apply_by, '%d-%b-%Y') if results.apply_by else None,
                'start_date': datetime.strftime(results.start_date, '%d-%b-%Y') if results.start_date else None,
                'end_date': datetime.strftime(results.end_date, '%d-%b-%Y') if results.end_date else None,
                'job_title': results.title if results.title else None
            }


def get_job_certificates(job_id: str, uow: PathfinderSQLUoW):
    with uow:
        results = list(uow.session.execute(
            "SELECT certificate_name, certificate_id, issued_by FROM job_certificates WHERE job_id = :job_id",
            dict(job_id=job_id)
        ))
        uow.session.close()
        if len(results) > 0:
            return [dict(r) for r in results]
        else:
            return False


def get_project_details_by_job_id(job_id: str, uow: PathfinderSQLUoW):
    with uow:
        results = uow.session.execute(
            """SELECT 
                loc.city, loc.country, acc.account_name AS account, prj.name AS project_name,  prj.status,
                prj.start_date, prj.end_date FROM job jb 
                LEFT JOIN location loc ON jb.location_id=loc.id 
                LEFT JOIN account acc ON jb.account_id=acc.id 
                LEFT JOIN project_job prj ON jb.project_id=prj.id
            WHERE job_id = :job_id""", dict(job_id=job_id)
        ).first()
        if not results:
            return False
        uow.session.close()
        return {
            'response': 'success',
            'project_name': results.project_name,
            'city': results.city,
            'country': results.country,
            'account': results.account,
            'start_date': datetime.strftime(results.start_date, '%d-%b-%Y') if results.start_date else None,
            'end_date': datetime.strftime(results.end_date, '%d-%b-%Y') if results.end_date else None,
            'status': results.status
        }

def get_project_details_by_job_id_bulk(job_ids: set, uow: PathfinderSQLUoW):
    with uow:
        query = "SELECT loc.city, loc.country, acc.account_name AS account, prj.name AS project_name,  prj.status, " \
                "prj.start_date, prj.end_date, jb.job_id FROM job jb LEFT JOIN location loc ON jb.location_id=loc.id " \
                "LEFT JOIN account acc ON jb.account_id=acc.id LEFT JOIN project_job prj ON jb.project_id=prj.id "
        if len(job_ids) == 1:
            query += "WHERE job_id = '{}'".format(list(job_ids)[0])
        else:
            query += "WHERE job_id IN {}".format(tuple(job_ids))
        results = uow.session.execute(query)
        if not results:
            return False
        uow.session.close()
        op_data = {}
        for result in results:
            if result.job_id in op_data:
                continue
            op_data[result.job_id] = {
                'response': 'success',
                'project_name': result.project_name,
                'city': result.city,
                'country': result.country,
                'account': result.account,
                'start_date': datetime.strftime(result.start_date, '%d-%b-%Y') if result.start_date else None,
                'end_date': datetime.strftime(result.end_date, '%d-%b-%Y') if result.end_date else None,
                'status': result.status
            }
        return op_data

def get_team_by_job_id(job_id: str, uow: PathfinderSQLUoW):
    with uow:
        hiring_manager = list(uow.session.execute("SELECT c.first_name, c.last_name, c.title FROM job j INNER JOIN "
                                                  "candidate "
                                           "c ON j.hiring_manager_id=c.candidate_id WHERE j.job_id = :job_id;",
            dict(job_id=job_id)
        ))
        if len(hiring_manager) > 0:
            hiring_manager = [dict(r) for r in hiring_manager]
            #return [dict(r) for r in hiring_manager]

        resource_manager = list(uow.session.execute("SELECT c.first_name, c.last_name, c.title FROM job j INNER JOIN "
                                                  "candidate "
                                                  "c ON j.resource_manager_id=c.candidate_id WHERE j.job_id = :job_id;",
                                                  dict(job_id=job_id)
                                                  ))
        uow.session.close()
        if len(resource_manager) > 0:
            resource_manager = [dict(r) for r in resource_manager]

        results =hiring_manager+resource_manager

        if len(results) > 0:
            return results
        else:
            return False


def get_additional_skills(mandatory_skills, secondary_skills, jd_text, role, tenant_id):
    from app import app
    jd_analysis_url = app.config['JD_ANALYSIS_URL']
    headers = {
        'accept': 'application/json',
        'Content-Type': 'application/json',
        'Tenant-Id': tenant_id
    }
    payload = {
        "role": role,
        "other_role": [""],
        "mandatory_skill": ",".join(mandatory_skills),
        "desired_skill": ",".join(secondary_skills),
        "skill_exp": {},
        "domain": "",
        "sub_domain": "",
        "additional_flag": True,
        "job_description": jd_text
    }
    url = "{}/external_analysis/".format(str(jd_analysis_url))
    response = requests.post(url, headers=headers, data=json.dumps(payload))
    result = response.json()
    additional_skills = []
    if result.get("inferred_skills"):
        additional_skills = list(set([itm["skill_name"] for itm in result.get("inferred_skills")]))
        return additional_skills
    return additional_skills

def get_skill_gap_analysis(candidate_id: str, job_id: str, ds_services: DSController, uow: PathfinderSQLUoW, tenant_id):
    with uow:
        skills_list = []
        fetch_candidate_skills = list(uow.session.execute(
            "SELECT name FROM skill WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        if len(fetch_candidate_skills) > 0:
            for skill in fetch_candidate_skills:
                skills_list.append(str(skill.name).lower())
        else:
            return {'response': False, 'message': 'No Candidate Skills Found'}

        fetch_job = uow.session.execute(
            "SELECT primary_skills, secondary_skills, job_description, title FROM job WHERE job_id = :job_id",
            dict(job_id=job_id)
        ).first()
        if fetch_job is not None:
            job = dict(fetch_job)
            if job['primary_skills'] is None:
                primary_skills = []
            else:
                primary_skills = [p_skill.lower() for p_skill in job['primary_skills']]
            if job['secondary_skills'] is None:
                secondary_skills = []
            else:
                secondary_skills = [s_skill.lower() for s_skill in job['secondary_skills']]

            additional_skills = get_additional_skills(primary_skills, secondary_skills, fetch_job.job_description,
                                                      fetch_job.title, tenant_id)
            primary_skills_formatted = []
            secondary_skills_formatted = []
            additional_skills_formatted = []
            additional_skills = list(set(additional_skills))
            for primary in primary_skills:
                temp = dict()
                temp['skill_name'] = primary
                temp['trending'] = False
                skill_trend_response = fetch_skills_trends_for_skill(primary, ds_services)
                if skill_trend_response['response']:
                    if len(skill_trend_response['trends']) > 0:
                        temp['trending'] = skill_trend_response['trends'][0]['trending']
                primary_skills_formatted.append(temp)
            for secondary in secondary_skills:
                temp = dict()
                temp['skill_name'] = secondary
                temp['trending'] = False
                skill_trend_response = fetch_skills_trends_for_skill(secondary, ds_services)
                if skill_trend_response['response']:
                    if len(skill_trend_response['trends']) > 0:
                        temp['trending'] = skill_trend_response['trends'][0]['trending']
                secondary_skills_formatted.append(temp)
            for additional in additional_skills:
                temp = dict()
                temp['skill_name'] = additional
                temp['trending'] = False
                skill_trend_response = fetch_skills_trends_for_skill(additional, ds_services)
                if skill_trend_response['response']:
                    if len(skill_trend_response['trends']) > 0:
                        temp['trending'] = skill_trend_response['trends'][0]['trending']
                additional_skills_formatted.append(temp)
            matched_primary = []
            non_match_primary = []
            primary_combined_skills_list = skills_list + primary_skills
            counter = Counter(primary_combined_skills_list)
            for key, value in counter.items():
                if value > 1:
                    matched_primary.append(key)
                elif value == 1:
                    non_match_primary.append(key)

            matched_secondary = []
            non_match_secondary = []
            secondary_combined_skills_list = skills_list + secondary_skills
            counter = Counter(secondary_combined_skills_list)
            for key, value in counter.items():
                if value > 1:
                    matched_secondary.append(key)
                elif value == 1:
                    non_match_secondary.append(key)
            matched_additional = []
            non_match_additional = []
            additional_combined_skills_list = skills_list + additional_skills
            counter = Counter(additional_combined_skills_list)
            for key, value in counter.items():
                if value > 1:
                    matched_additional.append(key)
                elif value == 1:
                    non_match_additional.append(key)
            return {
                'response': True,
                'primary_skills': primary_skills_formatted,
                'secondary_skills': secondary_skills_formatted,
                'additional_skills': additional_skills_formatted,
                'match': {'primary_skills': matched_primary, 'secondary_skills': matched_secondary,
                          'additional_skills': matched_additional},
                'non_match': {'primary_skills': non_match_primary, 'secondary_skills': non_match_secondary,
                              'additional_skills': non_match_additional}
            }
        else:
            return {'response': False, 'message': 'Job Not Found'}


def _get_recommended_job_apply_filter(filters: dict, uow: PathfinderSQLUoW) -> Tuple[List, List]:
    """
    It will prepare query for apply_filter functionality.
    """
    results: List = []
    jobs_list_for_recommendations: List = []
    response: bool = False

    with uow:
        filters_obj = FiltersController()
        standard_filters_list = []
        smart_job_filters_list = []
        if filters.get('standard_filters', False) is not False:
            standard_filters_list = filters_obj.prepare_standard_filters_list(filters['standard_filters'], uow)
        if len(filters['smart_job_filters']) > 0:
            smart_job_filters_list = filters_obj.prepare_smartjob_filters_list(
                filters['candidate_id'], filters['smart_job_filters'], uow
            )

        query = filters_obj.prepare_filter_query(standard_filters_list, smart_job_filters_list, [])
        if query[-5:] != 'WHERE' and query[-5:] != 'AND (':
            query += " LIMIT 500"
        else:
            query = query[:-5]
            query += " LIMIT 500"

        _results = list(uow.session.execute(query))
        jobs_list_for_recommendations = [str(job.job_id) for job in _results]
        results = [dict(job) for job in _results]
        response = True

    return response, results, jobs_list_for_recommendations, smart_job_filters_list


def _get_applied_interested_approved_rejected_negative_feedback_job_ids(tenant_id: str, candidate_id: str, \
                                                                        uow: PathfinderSQLUoW,
                                                                        tenant_access_control=None):
    column_name = 'job_id'
    applied_jobs = []
    check_applied_jobs = EntityService.get_applications_applied_by_candidate_id(candidate_id, uow)
    if check_applied_jobs:
        check_applied_jobs_df = pd.DataFrame(check_applied_jobs, columns=[column_name])
        applied_jobs = list(check_applied_jobs_df[column_name].values)
    interested_jobs = []
    check_interested_jobs = EntityService.get_express_interest_by_candidate_id(candidate_id, uow)
    if check_interested_jobs:
        check_interested_jobs_df = pd.DataFrame(check_interested_jobs, columns=['id', 'job_id', 'applied_on'])
        interested_jobs = list(check_interested_jobs_df[column_name].values)
    closed_jobs = []
    if tenant_access_control:
        closed_job_list = EntityService.get_tenant_specific_closed_jobs(tenant_access_control, uow)
        if closed_job_list:
            closed_jobs_df = pd.DataFrame(closed_job_list, columns=[column_name])
            closed_jobs = list(closed_jobs_df[column_name].values)
    pending_approval_jobs = []
    approval_rejected_jobs = []
    pending_approval = EntityService.get_application_custom_by_candidate_id(candidate_id, 'approval_pending', uow)
    approval_rejected = EntityService.get_application_custom_by_candidate_id(candidate_id, 'rejected', uow)
    if pending_approval:
        pending_approval_df = pd.DataFrame(pending_approval, columns=[column_name])
        pending_approval_jobs = list(pending_approval_df[column_name].values)
    if approval_rejected:
        approval_rejected_df = pd.DataFrame(approval_rejected, columns=[column_name])
        approval_rejected_jobs = list(approval_rejected_df[column_name].values)
    job_negative_feedbacks = []
    job_feedbacks_dict = {}
    job_feedbacks = EntityService.get_job_feedback_by_candidate_id(candidate_id, uow)
    if job_feedbacks:
        job_feedbacks_df = pd.DataFrame(job_feedbacks,
                                        columns=['job_id', 'id', 'preferred', 'rating', 'relevant', 'reason'])
        job_feedbacks_df.set_index('job_id', inplace=True)
        job_feedbacks_dict = job_feedbacks_df.T.to_dict()
        ## job_feedbacks_list = list(job_feedbacks_df.T.to_dict().values())
        job_negative_feedbacks = list(job_feedbacks_df[job_feedbacks_df['preferred'] == False].index)
    expired_jobs = []
    expired_list = EntityService.get_expired_jobs(uow)
    if expired_list:
        expired_jobs = expired_list
    return applied_jobs, interested_jobs, closed_jobs, pending_approval_jobs, approval_rejected_jobs,\
           job_negative_feedbacks, job_feedbacks_dict, expired_jobs


def _get_recommended_job_search_filter(payload: dict, elastic: ElasticUoW, uow: PathfinderSQLUoW, tenant_access_control: TenantAccessController, check_profile_completion : dict, page_limit: int, tenant_id: str, exclude_expired_job: bool):
    """
    It will prepare query for Job Search functionality.
    """
    results: List = []
    jobs_list_for_recommendations: List = []
    response: bool = False
    page_num = int(payload.get("pg_no", 1))
    start_from = 0
    if page_num != 1:
        start_from = 20 * (page_num - 1)
    job_count = 0
    print(check_profile_completion['unlock_smart_jobs'], "unlock jobs")
    with uow:
        filters_obj = FiltersController()
        standard_filters_list = {}
        smart_job_filters_list = {}
        if payload.get('standard_filters', False) is not False:
            group_sbu_check = tenant_access_control.get_group_sbu_param()
            standard_filters_list = filters_obj.prepare_standard_filters_list_for_es(payload['standard_filters'], uow, group_sbu_check)
        if check_profile_completion['unlock_smart_jobs']:
            if payload['smart_job_filters']:
                smart_job_filters_list = filters_obj.prepare_smartjob_filters_list_for_es(
                    payload['candidate_id'], payload['smart_job_filters'], uow
                )

    # print(standard_filters_list)
    # print(smart_job_filters_list)

    applied_jobs, interested_jobs, closed_jobs, pending_approval_jobs, approval_rejected_jobs, job_negative_feedbacks,\
        job_feedbacks_dict, expired_jobs = _get_applied_interested_approved_rejected_negative_feedback_job_ids(\
            tenant_id, payload['candidate_id'], uow, tenant_access_control)

    with elastic:
        q = Dict()
        q.query.bool.filter.bool.must = []
        q.query.bool.filter.bool.should = []
        q.query.bool.filter.bool.must_not = []

        exclude_zero_positions = {
                            "range": {
                                "open_positions": {
                                    "gt": 0
                                }
                            }
                        }
        existing_candidate = elastic.elastic_repo.get_candidate_by_id(payload['candidate_id'])
        custom_query = tenant_access_control.get_filter_job_code_query(existing_candidate)
        q.query.bool.filter.bool.must.append(exclude_zero_positions)
        if custom_query:
            q.query.bool.filter.bool.must.extend(custom_query)

        query_function = lambda query, operator: {
            'simple_query_string': {
                'query': query,
                'fields': ['project_details.skills', 'title', 'primary_skills', 'secondary_skills', 'job_description','additional_skills'], # To-do: 'additional skills'
                'default_operator': operator
            }
        }
        if "and" in payload['query'].lower().split():
            input_query = payload['query'].lower().split()
            query_list = [i for i in input_query if i != "and"]
            q.query.bool.filter.bool.must = [query_function(query, "and") for query in query_list if
                                 "and" in input_query and query is not [] and query is not None and query != '']

        elif "or" in payload['query'].lower().split():
            input_query = payload['query'].lower().split()
            query_list = [i for i in input_query if i != "or"]
            q.query.bool.filter.bool.should = [query_function(query, "or") for query in query_list if
                                   "or" in input_query and query is not [] and query is not None and query != '']

        elif "not" in payload['query'].lower().split():
            input_query = payload['query'].lower().split()
            query_list = input_query[:input_query.index('not')]
            q.query.bool.filter.bool.must = [query_function(query, "and") for query in query_list if
                                 query is not [] and query is not None and query != '']
        else:
            query = payload['query']
            if query is not [] and query is not None and query != '':
                q.query.bool.filter.bool.must.append(query_function(query, "and"))
        if payload['location'] is not [] and payload['location'] is not None and payload['location'] != '':
            location = payload['location'].split(' | ')
            country_info = location[-1]
            location.pop()
            city_state = ' AND '.join("'" + each + "'" for each in location)
            query_string = f"(({city_state}) OR ({location[0]})) AND '{country_info}'"
            loc_q_string = Dict()
            loc_q_string.query_string.query = query_string
            # loc_q_string.query_string.query = ' AND '.join(["'" + each + "'" for each in location])
            loc_q_string.query_string.fields = ['location.city', 'location.country', 'location.state']
            q.query.bool.filter.bool.must.append(loc_q_string)

        # must not (exclusion)
        if applied_jobs:
            applied_ids_query = {'ids': {'values': applied_jobs}}
            q.query.bool.filter.bool.must_not.append(applied_ids_query)
        if interested_jobs:
            interested_ids_query = {'ids': {'values': interested_jobs}}
            q.query.bool.filter.bool.must_not.append(interested_ids_query)
        if closed_jobs:
            closed_ids_query = {'ids': {'values': closed_jobs}}
            q.query.bool.filter.bool.must_not.append(closed_ids_query)
        if pending_approval_jobs:
            pending_approval_ids_query = {'ids': {'values': pending_approval_jobs}}
            q.query.bool.filter.bool.must_not.append(pending_approval_ids_query)
        if approval_rejected_jobs:
            approval_rejected_ids_query = {'ids': {'values': approval_rejected_jobs}}
            q.query.bool.filter.bool.must_not.append(approval_rejected_ids_query)
        if job_negative_feedbacks:
            negative_feedbacks_ids_query = {'ids': {'values': job_negative_feedbacks}}
            q.query.bool.filter.bool.must_not.append(negative_feedbacks_ids_query)
        if ((smart_job_filters_list.get('smart_job_eligible', False) is False)
                and (smart_job_filters_list.get('smart_job_skills', False) is False)
                and (smart_job_filters_list.get('smart_job_preferences', False) is False)):
            if payload.get("show_jobs", False) is not False and payload.get("show_jobs"):
                show_ids_query = {'ids': {'values': payload.get("show_jobs")}}
                q.query.bool.filter.bool.must_not.append(show_ids_query)
        if exclude_expired_job and expired_jobs:
            expired_jobs_ids_query = {'ids': {'values': expired_jobs}}
            q.query.bool.filter.bool.must_not.append(expired_jobs_ids_query)

        if standard_filters_list:
            #standard_filters_query = Dict()
            #standard_filters_query.bool.should = []
            if standard_filters_list['department_list']:
                department_query = Dict()
                department_query["terms"] = {"department.keyword" :  standard_filters_list['department_list']}
                q.query.bool.filter.bool.must.append(department_query)
            if standard_filters_list['title_list']:
                titel_query = Dict()
                titel_query["terms"] = {"title.keyword": standard_filters_list['title_list']}
                q.query.bool.filter.bool.must.append(titel_query)
            if standard_filters_list['account_list']:
                account_query = Dict()
                account_query["terms"] = {"account_id.keyword": standard_filters_list['account_list']}
                q.query.bool.filter.bool.must.append(account_query)
            if standard_filters_list['grade_list']:
                grade_query = Dict()
                grade_query["terms"] = {"grade.grade_code.keyword": standard_filters_list['grade_list']}
                q.query.bool.filter.bool.must.append(grade_query)
            if standard_filters_list['start_date'] not in (None, ''):
                startdate_query = Dict()
                startdate_query["range"] = {"start_date": {"gte" :  standard_filters_list['start_date'] }}
                q.query.bool.filter.bool.must.append(startdate_query)
            if standard_filters_list['hiring_manager_list']:
                hr_manager_query = Dict()
                hr_manager_query["terms"] = {"hiring_manager_id.keyword": standard_filters_list['hiring_manager_list']}
                q.query.bool.filter.bool.must.append(hr_manager_query)
            if standard_filters_list['experience_dict']:
                experience_upper_query = Dict()
                experience_lower_query = Dict()
                experience_upper_query["range"] = {"experience_upper": {"lte": standard_filters_list['experience_dict']["upper"]}}
                experience_lower_query["range"] = {"experience_lower": {"gte": standard_filters_list['experience_dict']["lower"]}}
                q.query.bool.filter.bool.must.append(experience_lower_query)
                q.query.bool.filter.bool.must.append(experience_upper_query)
            if standard_filters_list['job_id_list']:
                job_id_query = Dict()
                job_id_query["terms"] = {"job_id.keyword": standard_filters_list['job_id_list']}
                q.query.bool.filter.bool.must.append(job_id_query)
            # if len(standard_filters_list['role_id_list']) > 0:
            #     role_id_query = Dict()
            #     role_id_query["terms"] = {"role_id.keyword": standard_filters_list['role_id_list']}
            #     q.query.bool.filter.bool.must.append(role_id_query)
            if standard_filters_list['job_family_list']:
                job_family_id_query = Dict()
                job_family_id_query["terms"] = {"function_id.keyword": standard_filters_list['job_family_list']}
                q.query.bool.filter.bool.must.append(job_family_id_query)
            if standard_filters_list['sub_grade_list']:
                sub_grade_query = Dict()
                sub_grade_query["terms"] = {"sub_grade.sub_grade_code.keyword": standard_filters_list['sub_grade_list']}
                q.query.bool.filter.bool.must.append(sub_grade_query)
            if group_sbu_check:
                if standard_filters_list.get('group_sbu_list'):
                    group_sbu_query = Dict()
                    group_sbu_query["terms"] = {"grp_sbu_id.keyword": standard_filters_list.get('group_sbu_list')}
                    q.query.bool.filter.bool.must.append(group_sbu_query)



        if smart_job_filters_list.get('smart_job_preferences', False) is not False:
            print(" prefences in")
            print(smart_job_filters_list['smart_job_preferences'])
            preferences_query = Dict()
            preferences_query.bool.should = []
            if smart_job_filters_list['smart_job_preferences']:
                if smart_job_filters_list['smart_job_preferences']['accounts']:
                    sj_account_query = Dict()
                    sj_account_query["terms"] = {"account_id.keyword": smart_job_filters_list['smart_job_preferences']['accounts']}
                    preferences_query.bool.should.append(sj_account_query)
                if smart_job_filters_list['smart_job_preferences']['functions']:
                    sj_functions_query = Dict()
                    sj_functions_query["terms"] = {"function_id.keyword": smart_job_filters_list['smart_job_preferences']['functions']}
                    preferences_query.bool.should.append(sj_functions_query)
                if smart_job_filters_list['smart_job_preferences']['grades']:
                    sj_grade_query = Dict()
                    sj_grade_query["terms"] = {"grade_id.keyword": smart_job_filters_list['smart_job_preferences']['grades']}
                    preferences_query.bool.should.append(sj_grade_query)
                if smart_job_filters_list['smart_job_preferences']['locations']:
                    for each_location in smart_job_filters_list['smart_job_preferences']['locations']:
                        sr_locations_query = Dict()
                        sr_location = each_location.split('|')
                        sr_locations_query.query_string.query = ' AND '.join(["'"+each+"'" for each in sr_location])
                        sr_locations_query.query_string.fields = ['location.city', 'location.country', 'location.state']
                        preferences_query.bool.should.append(sr_locations_query)
                if smart_job_filters_list['smart_job_preferences']['managers']:
                    sj_resource_manager_query = Dict()
                    sj_resource_manager_query["terms"] = {"resource_manager_id.keyword": smart_job_filters_list['smart_job_preferences']['managers']}
                    preferences_query.bool.should.append(sj_resource_manager_query)
                    sj_resource_manager_query_2 = Dict()
                    sj_resource_manager_query_2["terms"] = {"hiring_manager_id.keyword": smart_job_filters_list['smart_job_preferences']['managers']}
                    preferences_query.bool.should.append(sj_resource_manager_query_2)
                if smart_job_filters_list['smart_job_preferences']['skills']:
                    sr_job_skills_pref_query = Dict()
                    sr_job_skills_pref_query.query_string.query = \
                        ' OR '.join(["\""+each.replace("/","\\/")+"\"" for each in smart_job_filters_list['smart_job_preferences']['skills']])
                    sr_job_skills_pref_query.query_string.fields = ['primary_skills',
                                                               'secondary_skills', 'additional_skills']  # to-do: additional skills
                    preferences_query.bool.should.append(sr_job_skills_pref_query)
                if smart_job_filters_list['smart_job_preferences']['roles']:
                    sr_role_id_query = Dict()
                    sr_role_id_query["terms"] = {"role_id.keyword": smart_job_filters_list['smart_job_preferences']['roles']}
                    preferences_query.bool.should.append(sr_role_id_query)
                if smart_job_filters_list['smart_job_preferences']['titles']:
                    sr_titel_query = Dict()
                    sr_titel_query["terms"] = {"title.keyword": smart_job_filters_list['smart_job_preferences']['titles']}
                    preferences_query.bool.should.append(sr_titel_query)
                print(preferences_query.bool.should)
                print(len(preferences_query.bool.should))
                if preferences_query.bool.should:
                    q.query.bool.filter.bool.must.append(preferences_query)

        if smart_job_filters_list.get('smart_job_skills', False) is not False:
            if smart_job_filters_list['smart_job_skills']:
                sr_job_skills_query = Dict()
                sr_job_skills_query.query_string.query = ' OR '.join(["\""+each.replace("/","\\/")+"\"" for each in smart_job_filters_list['smart_job_skills']])
                sr_job_skills_query.query_string.fields = ['primary_skills', 'secondary_skills','additional_skills']
                q.query.bool.filter.bool.must.append(sr_job_skills_query)
        #print(json.dumps(q.to_dict()))
        job_count = 0
        try:
            job_count_result = elastic.elastic_repo.job_count(q.to_dict())
            job_count = job_count_result.get("count", 0)
        except Exception as e:
            print("[Exception while working with elastic]")
            print(e)
        ds_flag = False
        if (check_profile_completion['unlock_smart_jobs']
         and (
                 (smart_job_filters_list.get('smart_job_eligible', False) is not False)
                 or (smart_job_filters_list.get('smart_job_skills', False) is not False)
                 or (smart_job_filters_list.get('smart_job_preferences', False) is not False)
         )
         ):
            START = 0
            RANGE = 10000
            ds_flag = True
        else:
            START = start_from
            RANGE = page_limit
        results = list()
        job_feedbacks_dict['applied_jobs'] = applied_jobs
        jobs_list_for_recommendations = list()
        """
        smart_job_sorting payload is modified for elastic query and hence storing 
        the actual payload for further usage (Ref function: _sort_recommended_job)
        """
        actual_sort_payload = payload['smart_job_sorting']
        n_count = [itm.get("value") for itm in payload["smart_job_filters"]].count('N')
        if n_count == 3:
            if payload['smart_job_sorting'] == 'open_positions':
                pass
            else:
                if payload['smart_job_sorting'] == "hot_job":
                    pass
                else:
                    payload['smart_job_sorting'] = 'posted_date'
        else:
            if payload['smart_job_sorting'] == 'relevance':
                payload['smart_job_sorting'] = 'open_positions'
        while (job_count and ((ds_flag and START < job_count) or (not ds_flag and START/RANGE < page_num))): # For DS, Run till all jobs been fetched and with toggles off query only for the specific page number
            q['from'] = START
            q['size'] = min(job_count,RANGE)
            q['sort'] = [{ payload['smart_job_sorting']:   { 'order': 'desc' }}]
            # print(json.dumps(q.to_dict()))
            try:
                _results = elastic.elastic_repo.job_search(
                    q.to_dict(),
                    [
                        'job_id', 'title', 'apply_by', 'posted_date', 'location', 'account.account_name',
                        'project_details.name', 'open_positions', 'start_date', 'experience_lower',
                        'grade.grade_code', 'hot_job', 'role_id', 'grade_id', 'location_id', 'account_id',
                        'primary_skills', 'secondary_skills', 'additional_skills', 'resource_manager_id'
                    ]
                )

                # PF-3017: Fetching postgres data for all job ids at once to reduce processing time.
                job_ids = set()
                for hit_data in _results['hits']['hits']:
                    if hit_data['_source'] and hit_data['_source']['job_id']:
                        job_ids.add(hit_data['_source']['job_id'])
                bulk_project_details = get_project_details_by_job_id_bulk(job_ids, uow)

                for hit_data in _results['hits']['hits']:
                    if hit_data['_source']:
                        project_details = bulk_project_details.get(hit_data['_source']['job_id'], False)
                        if project_details and project_details.get('account', None) is not None:
                            if hit_data.get('account', None) is None:
                                hit_data['_source']['account'] = {}
                            hit_data['_source']['account']['account_name'] = project_details['account']

            except Exception as e:
                print("[Exception while working with elastic]")
                print(e)
            if _results.get('hits').get('total').get('value'):
                df = pd.DataFrame(_results['hits']['hits'])
                results_iteration = list(df['_source'].values)
                results.extend(results_iteration)
                df2 = pd.DataFrame(results)
                jobs_list_for_recommendations_iteration = list(df2['job_id'].values)
                jobs_list_for_recommendations.extend(jobs_list_for_recommendations_iteration)
            START += RANGE # min(job_count,RANGE)
        response = True
        payload['smart_job_sorting'] = actual_sort_payload # retaining actual sort payload
        if not results:
            response = False
    return response, results, jobs_list_for_recommendations, smart_job_filters_list, job_count, job_feedbacks_dict


def _update_card_details(temp: Dict, job: Dict, bookmarked_jobs: Dict, uow: PathfinderSQLUoW, applications_data=None):
    # PF-3017: Added condition to check if application count data is already fetched.
    if applications_data is None:
        applicants = EntityService.get_application_count_by_job_id(job['job_id'], uow)
        if applicants:
            temp['card_details']['applicants_count'] = applicants.applicants_count
    else:
        applicants = applications_data.get(job['job_id'], None)
        if applicants:
            temp['card_details']['applicants_count'] = applicants['applicants_count']
    temp['card_details']['bookmarked'] = False
    temp['card_details']['bookmark_id'] = None
    if bookmarked_jobs.get(job['job_id'], False) is not False:
        temp['card_details']['bookmarked'] = bookmarked_jobs[str(job['job_id'])]['bookmarked']
        temp['card_details']['bookmark_id'] = bookmarked_jobs[str(job['job_id'])]['bookmark_id']
    today = datetime.date(datetime.today())
    try:
        posted_date = datetime.strptime(temp['card_details']['posted_date'], '%Y-%m-%d').date()
        delta_days = today - posted_date
    except:
        posted_date = datetime.datetime.strptime("2018-01-01","%Y-%m-%d")
        delta_days = timedelta(0)
    try:
        apply_by_date = datetime.strptime(temp['card_details']['apply_by'], '%Y-%m-%d').date()
        apply_by_days = apply_by_date - today
    except:
        apply_by_date = today + timedelta(days=30)
        apply_by_days = apply_by_date - today
    temp['card_details']['posted_days'] = str(delta_days.days) + ' Days Ago'
    temp['card_details']['days_left'] = apply_by_days.days
    temp['card_details']['posted_date'] = posted_date.__format__('%d-%b-%Y')
    temp['card_details']['apply_by'] = apply_by_date.__format__('%d-%b-%Y')


def _update_apply_filters_card_details(temp: Dict, job: Dict, bookmarked_jobs: Dict, uow: PathfinderSQLUoW,
                                       applications_data = None):
    temp['card_details'] = job
    temp['card_details']['applicants_count'] = 0
    _update_card_details(temp, job, bookmarked_jobs, uow)


def _update_job_search_card_details(temp: Dict, job: Dict, bookmarked_jobs: Dict, uow: PathfinderSQLUoW,
                                    applications_data=None):
    if "account" not in job.keys():
        job['account'] = {"account_name": "N/A"}
    if "project_details" not in job.keys():
        job['project_details'] = {'name': "N/A"}
    if "grade_id" not in job.keys():
        job['grade_id'] = None
        job['grade'] = {"grade_code": None, "grade_level": None}
    card_details = {
        'account_id': job['account_id'],
        'apply_by': job['apply_by'],
        'applicants_count': 0,
        'experience_lower': job['experience_lower'],
        'grade_id': job['grade_id'],
        'hot_job': job['hot_job'],
        'job_title': job['title'],
        'location_id': job['location_id'],
        'open_positions': job['open_positions'],
        'primary_skills': job['primary_skills'],
        'posted_date': job['posted_date'],
        'project_name': job['project_details']['name'],
        'role_id': job['role_id'],
        'resource_manager_id': job['resource_manager_id'],
        'secondary_skills': job['secondary_skills'],
        'additional_skills': job.get('additional_skills'),
        'start_date': job['start_date'],
    }
    account_name = job['account']['account_name'] if isinstance(job['account'],dict) and 'account_name' in job['account'] else ""
    city = job['location']['city'] if isinstance(job['location'],dict) and 'city' in job['location'] else ""
    country = job['location']['country'] if isinstance(job['location'],dict) and 'country' in job['location'] else ""
    grade_code = job['grade']['grade_code'] if isinstance(job['grade'],dict) and 'grade_code' in job['grade'] else ""
    project_name = job['project_details']['name'] if isinstance(job['project_details'],dict) and 'name' in job['project_details'] else ""
    card_details.update({'account_name':account_name})
    card_details.update({'city':city})
    card_details.update({'country':country})
    card_details.update({'grade_code':grade_code})
    card_details.update({'project_name':project_name})
    temp['card_details'] = card_details
    _update_card_details(temp, job, bookmarked_jobs, uow, applications_data)


def _update_smart_jobs(
        payload: Dict, temp: Dict, job: Dict, skills_list: List[str], job_recommendations: Dict,
        check_profile_completion: Dict, uow: PathfinderSQLUoW, cand_details_passed=False,
        candidate_preferences=None, candidate_details=None):
    account_list = grade_list = location_list = manager_list = role_list = skills_pref_list = titles_list = []
    preferences_match = {
        'role_preferences': False,
        'grade_preferences': False,
        'location_preferences': False,
        'skill_preferences': False,
        'account_preferences': False,
        'manager_preferences': False,
        'title_preferences': False
    }
    preference_match_count = 0
    # PF-3017: Added condition to check if candidate preference details is already fetched.
    if cand_details_passed:
        if candidate_preferences is not None:
            if job['role_id'] in candidate_details.get('role_list', []):
                preferences_match['role_preferences'] = True
                preference_match_count += 1
            if job['grade_id'] in candidate_details.get('grade_list', []):
                preferences_match['grade_preferences'] = True
                preference_match_count += 1
            if job['location_id'] in candidate_details.get('location_list', []):
                preferences_match['location_preferences'] = True
                preference_match_count += 1
            if job['account_id'] in candidate_details.get('account_list', []):
                preferences_match['account_preferences'] = True
                preference_match_count += 1
            if job['resource_manager_id'] in candidate_details.get('manager_list', []):
                preferences_match['manager_preferences'] = True
                preference_match_count += 1
            if job['title'].lower() in candidate_details.get('titles_list', []):
                preferences_match['title_preferences'] = True
                preference_match_count += 1

            # ------------
            secondary_found = False
            additional_found = False
            primary_found = False
            # ---- primary skills
            for jb in job["primary_skills"]:
                if str(jb).lower().strip() in candidate_details.get('skills_pref_list', []):
                    primary_found = True
            # ---- secondary skills
            for jb in job["secondary_skills"]:
                if str(jb).lower().strip() in candidate_details.get('skills_pref_list', []):
                    secondary_found = True
            # ---- additional skills
            for jb in job['additional_skills']:
                if str(jb).lower().strip() in candidate_details.get('skills_pref_list', []):
                    additional_found = True

            if primary_found or secondary_found or additional_found:
                preferences_match['skill_preferences'] = True
                preference_match_count += 1
    else:
        _preferences = EntityService.get_preferences_by_candidate_id(payload['candidate_id'], uow)
        if _preferences is not None:
            _account_pref = EntityService.get_account_preferences_by_preferences_id(_preferences.preferences_id, uow)
            _grade_pref = EntityService.get_grade_preferences_by_preferences_id(_preferences.preferences_id, uow)
            _location_pref = EntityService.get_location_preferences_by_preferences_id(_preferences.preferences_id, uow)
            _manager_pref = EntityService.get_manager_preferences_by_preferences_id(_preferences.preferences_id, uow)
            _role_pref = EntityService.get_role_preferences_by_preferences_id(_preferences.preferences_id, uow)
            _skill_pref = EntityService.get_skill_preferences_by_preferences_id(_preferences.preferences_id, uow)
            _title_pref = EntityService.get_title_preferences_by_preferences_id(_preferences.preferences_id, uow)
            # Preferences Fetch
            account_list = [account.account_id for account in _account_pref]
            grade_list = [grade.grade_id for grade in _grade_pref]
            location_list = [location.location_id for location in _location_pref]
            manager_list = [manager.manager_id for manager in _manager_pref]
            role_list = [role.role_id for role in _role_pref]
            skills_pref_list = [str(skill.skill_name).strip().lower() for skill in _skill_pref]
            titles_list = [str(title.title).strip().lower() for title in _title_pref]
            if job['role_id'] in role_list:
                preferences_match['role_preferences'] = True
                preference_match_count += 1
            if job['grade_id'] in grade_list:
                preferences_match['grade_preferences'] = True
                preference_match_count += 1
            if job['location_id'] in location_list:
                preferences_match['location_preferences'] = True
                preference_match_count += 1
            if job['account_id'] in account_list:
                preferences_match['account_preferences'] = True
                preference_match_count += 1
            if job['resource_manager_id'] in manager_list:
                preferences_match['manager_preferences'] = True
                preference_match_count += 1
            if job['title'].lower() in titles_list:
                preferences_match['title_preferences'] = True
                preference_match_count += 1

            # ------------
            secondary_found = False
            additional_found = False
            primary_found = False
            #---- primary skills
            for jb in job["primary_skills"]:
                if str(jb).lower().strip() in skills_pref_list:
                    primary_found = True
            # ---- secondary skills
            for jb in job["secondary_skills"]:
                if str(jb).lower().strip() in skills_pref_list:
                    secondary_found = True
            # ---- additional skills
            for jb in job['additional_skills']:
                if str(jb).lower().strip() in skills_pref_list:
                    additional_found = True

            if primary_found or secondary_found or additional_found:
                preferences_match['skill_preferences'] = True
                preference_match_count += 1
    primary_skills = secondary_skills = []
    #if job['primary_skills'] is not None:
    # PF-2929: Removing the 'n/a' value from primary skills
    primary_skills = [p_skill.lower().strip() for p_skill in job['primary_skills'] if not p_skill.lower().strip() == 'n/a']
    #if job['secondary_skills'] is not None:
    # PF-2929: Removing the 'n/a' value from primary skills
    secondary_skills = [s_skill.lower().strip() for s_skill in job['secondary_skills'] if not s_skill.lower().strip() == 'n/a']
    additional_skills = []
    if 'additional_skills' in job and isinstance(job['additional_skills'],list):
        additional_skills = [a_skill.lower().strip() for a_skill in job['additional_skills']]
    # PF-2929: We were getting additional skills from ds service
    # and was not able to get match percentage more than 10% so removed considering
    # additional skills, to get `match` as `strong_match` or `good_match`
    combined_job_skills = set(primary_skills + secondary_skills)
    combined_skills_list = skills_list + list(combined_job_skills)
    counter = Counter(combined_skills_list)
    matched_count = 0
    for key, value in counter.items():
        if value > 1:
            matched_count += 1

    cmb_job_skills = list(combined_job_skills)

    combined_skills_list = skills_list + list(set(additional_skills))
    new_counter = Counter(combined_skills_list)
    for key, value in new_counter.items():
        if value > 1:
            matched_count += 1
            cmb_job_skills.append(key)

    temp['smart_jobs_features']['count_of_total_skills'] = len(cmb_job_skills)
    temp['smart_jobs_features']['count_of_matching_skills'] = matched_count
    temp['smart_jobs_features']['hot_job'] = temp['card_details']['hot_job']
    temp['smart_jobs_features']['rank'] = 0
    temp['smart_jobs_features']['match_percent'] = 0
    temp['smart_jobs_features']['match'] = None
    temp['smart_jobs_features']['new_job'] = False
    if len(job_recommendations.values()) > 0:
        temp['smart_jobs_features']['rank'] = job_recommendations[temp['job_id']]
        # PF-2929: We were getting additional skills from ds service
        # and was not able to get match percentage more than 10% so removed considering
        # additional skills, to get `match` as `strong_match` or `good_match`
        # here we are considering those additional skills which got matched with the user skills
        job_skills = primary_skills + secondary_skills + cmb_job_skills
        job_skills = set(job_skills)
        match_percent = (matched_count / len(job_skills)) * 100
        temp['smart_jobs_features']['match_percent'] = match_percent
        if job_recommendations[job['job_id']] <= 20 and preference_match_count >= 2 \
                and match_percent >= 60:
            temp['smart_jobs_features']['match'] = 'Strong Match'
        elif job_recommendations[temp['job_id']] <= 20 and \
                (preference_match_count > 0 and preference_match_count < 2) \
                and match_percent >= 60:
            temp['smart_jobs_features']['match'] = 'Good Match'
        # else:
        #     temp['smart_jobs_features']['match'] = ''
    today = datetime.date(datetime.today())
    delta_days = today - parser.parse(temp['card_details']['posted_date']).date()
    if delta_days.days < 15:
        temp['smart_jobs_features']['new_job'] = True
    temp['smart_jobs_features']['preferences_match'] = preferences_match
    temp['preferences_match_count'] = preference_match_count
    return preferences_match


def _sort_recommended_job(payload: Dict, check_profile_completion: Dict, complete_job_results: List[Dict]):
    if payload.get('smart_job_sorting', False) is not False:
        if payload['smart_job_sorting'] == 'preferences' and check_profile_completion['unlock_smart_jobs']:
            complete_job_results.sort(key=lambda e: e['preferences_match_count'], reverse=True)
        if payload['smart_job_sorting'] == 'relevance' and check_profile_completion['unlock_smart_jobs']:
            complete_job_results.sort(key=lambda e: e['smart_jobs_features']['rank'])
        if payload['smart_job_sorting'] == 'posted_date':
            complete_job_results.sort(
                key=lambda e: datetime.strptime(e['card_details']['posted_date'], '%d-%b-%Y'), reverse=True
            )
        if payload['smart_job_sorting'] == 'apply_date':
            complete_job_results.sort(
                key=lambda e: datetime.strptime(e['card_details']['apply_by'], '%d-%b-%Y'), reverse=True
            )
        if payload['smart_job_sorting'] == 'open_positions':
            complete_job_results.sort(
                key=lambda e: e['card_details']['open_positions'], reverse=True
            )
        if payload['smart_job_sorting'] == 'hot_job':
            complete_job_results.sort(
                key=lambda e: e['smart_jobs_features']['hot_job'], reverse=True
            )
    else:
        complete_job_results.sort(
            key=lambda e: datetime.strptime(e['card_details']['posted_date'], '%d-%b-%Y'), reverse=True )


def get_recommended_jobs(
        payload: dict, elastic: ElasticUoW, ds_services: DSController,
        uow: PathfinderSQLUoW, rules_services: RulesController, tenant_id: str, job_search = True,
        auto_suggestion_off = False):
    complete_job_results = smart_job_filters_list = []
    total_results_count = 0
    ds_recommended_jobs_count = 0
    ds_recommendation_enabled = False
    PAGE_LIMIT = int(app.config['ETC'].get('page_limit', 20))
    tenant_access_control = TenantAccessController(tenant_id)
    resume_mandatory_check = tenant_access_control.get_resume_mandate_param()
    sec_skill_mandatory_check = tenant_access_control.get_sec_skill_mandate_param()
    profile_strength_limit = tenant_access_control.get_profile_completion_param()
    exclude_expired_job = tenant_access_control.get_exclude_expired_jobs_param()
    check_profile_completion = get_profile_completion_by_candidate_id(payload['candidate_id'], uow,
                                                                      resume_mandatory_check, sec_skill_mandatory_check, profile_strength_limit)
    # print(check_profile_completion['unlock_smart_jobs'], check_profile_completion)
    response, results, jobs_list_for_recommendations, smart_job_filters_list, total_results_count, job_feedbacks_dict = _get_recommended_job_search_filter(payload, elastic, uow, tenant_access_control, check_profile_completion, PAGE_LIMIT, tenant_id, exclude_expired_job)
    applied_jobs = job_feedbacks_dict.get('applied_jobs')
    if applied_jobs:
        del job_feedbacks_dict['applied_jobs']
    if not response:
        raise TdpException(TEM.INVALID_SEARCH_STRING, TEC.INVALID_SEARCH_STRING)
    #print(response, results, jobs_list_for_recommendations, len(jobs_list_for_recommendations))
    fetch_bookmark = EntityService.get_bookmark_by_candidate_id(payload['candidate_id'], uow)
    skills_list = EntityService.get_all_skill_names_by_candidate_id(payload['candidate_id'], uow)

    bookmarked_jobs = {}
    for bookmark in fetch_bookmark:
        bookmarked_jobs[str(bookmark.job_id)] = {'bookmarked': True, 'bookmark_id': bookmark.bookmark_id}

    # Rules Engine Call
    rules_engine_job_response_list = rules_services.get_filtered_jobs_list_for_recommendation(
        jobs_list_for_recommendations,
        candidate_id=payload['candidate_id'],
        results_size=len(jobs_list_for_recommendations),
        source_fields=[],
        tenant_id=tenant_id
    )
    # print('Job list after invoking rules engine:', rules_engine_job_response_list)
    if isinstance(rules_engine_job_response_list, dict) and \
            rules_engine_job_response_list['response'] is False:
        raise TdpException(TEM.RULES_APPLICATION_FAILURE, TEC.RULES_APPLICATION_FAILURE)
    rules_engine_job_response_dict = {}
    for job in rules_engine_job_response_list['results']:
        rules_engine_job_response_dict[job['job_id']] = {
            'can_apply': job['can_apply'],
            'messages': job['messages'],
            'express_interest': True if not job['can_apply'] else False
        }

    # DS Service Call
    ds_flag = False
    job_recommendations = {}
    if (check_profile_completion['unlock_smart_jobs']
            and (
                (smart_job_filters_list.get('smart_job_eligible', False) is not False)
                or (smart_job_filters_list.get('smart_job_skills', False) is not False)
                or (smart_job_filters_list.get('smart_job_preferences', False) is not False)
            )
        ):
        jobs_ids_list_after_rules = manage_job_id_tenant_specific_for_ds(rules_engine_job_response_list['results'], reverse=False,\
                                                                         rules_engine=smart_job_filters_list.get('smart_job_eligible', False))
        ##jobs_ids_list = jobs_ids_list_after_rules if rules_flag else jobs_list_for_recommendations
        recommendations = ds_services.fetch_job_recommendations(payload['candidate_id'], jobs_ids_list_after_rules)
        # print(f'Job sample list returned from DS:{recommendations}')
        ds_flag = True
        if recommendations['response'] and 'results' in recommendations and recommendations['results']:
            ds_recommendation_enabled = True
            ds_recommended_jobs_count = len(recommendations['results'])
            recommendations['results'] = manage_job_id_tenant_specific_for_ds(recommendations['results'], True)
            ##results = recommendations['results']
            #for recommendation in recommendations['results']:
            #    job_recommendations[recommendation['job_id']] = recommendation['rank']
            recommendations_df = pd.DataFrame(recommendations['results'])
            recommendations_df.set_index('job_id', inplace=True)
            job_recommendations = recommendations_df.to_dict()['rank']
    # today = datetime.date(datetime.today())
    # @ [PF-2620]
    results_df = pd.DataFrame(results)
    # results_df.fillna('', inplace=True) # might require in future
    results_df.additional_skills = results_df.additional_skills.apply(
        lambda d: d if isinstance(d, list) else [])  # if additional skill is nan, fill it with []
    #
    if ds_flag or (not ds_flag and len(results) != len(rules_engine_job_response_dict)):
        results_df.set_index('job_id', inplace=True)
        if ds_flag:
            keys = list(job_recommendations.keys())
            if payload.get("show_jobs", False) is not False and payload.get("show_jobs"):
                keys = list(set(keys) - set(payload.get("show_jobs")))
        else:
            keys = list(rules_engine_job_response_dict.keys())
        results_limited_df = results_df.loc[set(results_df.index).intersection(keys)]
        results_limited_df.reset_index(inplace=True)
        results = list(results_limited_df.T.to_dict().values())
    else:
        results = list(results_df.T.to_dict().values())
    #
    complete_job_results = []
    try:
        # PF-3017: Fetching candidate preference details
        candidate_preferences = EntityService.get_preferences_by_candidate_id(payload['candidate_id'], uow)
        candidate_details = {
            'account_list': [],
            'grade_list': [],
            'location_list': [],
            'manager_list': [],
            'role_list': [],
            'skills_pref_list': [],
            'titles_list': [],
        }
        if candidate_preferences is not None:
            _account_pref = EntityService.get_account_preferences_by_preferences_id(candidate_preferences.preferences_id, uow)
            _grade_pref = EntityService.get_grade_preferences_by_preferences_id(candidate_preferences.preferences_id, uow)
            _location_pref = EntityService.get_location_preferences_by_preferences_id(candidate_preferences.preferences_id, uow)
            _manager_pref = EntityService.get_manager_preferences_by_preferences_id(candidate_preferences.preferences_id, uow)
            _role_pref = EntityService.get_role_preferences_by_preferences_id(candidate_preferences.preferences_id, uow)
            _skill_pref = EntityService.get_skill_preferences_by_preferences_id(candidate_preferences.preferences_id, uow)
            _title_pref = EntityService.get_title_preferences_by_preferences_id(candidate_preferences.preferences_id, uow)
            # Preferences Fetch
            candidate_details['account_list'] = [account.account_id for account in _account_pref]
            candidate_details['grade_list'] = [grade.grade_id for grade in _grade_pref]
            candidate_details['location_list'] = [location.location_id for location in _location_pref]
            candidate_details['manager_list'] = [manager.manager_id for manager in _manager_pref]
            candidate_details['role_list'] = [role.role_id for role in _role_pref]
            candidate_details['skills_pref_list'] = [str(skill.skill_name).strip().lower() for skill in _skill_pref]
            candidate_details['titles_list'] = [str(title.title).strip().lower() for title in _title_pref]
        # PF-3017: Fetching application_count data for all valid job ids.
        job_ids = set([job['job_id'] for job in results if job['job_id'] is not None and job['job_id'].strip() != ""])
        applications_data = EntityService.get_application_count_by_job_id_bulk(job_ids, uow)
        for job in results[:]:
            temp = {
                'job_id': job['job_id'],
                'card_details': {},
                'job_feedback': {
                    'action_performed': False,
                    'preferred': False
                },
                'smart_jobs_features': {},
                'messages': rules_engine_job_response_dict[job['job_id']]['messages'],
                'can_apply': rules_engine_job_response_dict[job['job_id']]['can_apply']
            }
            if job_feedbacks_dict and job['job_id'] in job_feedbacks_dict:
                temp['job_feedback']['action_performed'] = True
                temp['job_feedback']['preferred'] = True # OR job_feedbacks_dict[job['job_id']]['preferred'] # --> since negative feedback job_ids are already excluded, so all preferred would be True ##job_feedback.preferred
            if rules_engine_job_response_dict[job['job_id']].get('express_interest', False) is not False:
                temp['express_interest'] = rules_engine_job_response_dict[job['job_id']]['express_interest']
            _update_job_search_card_details(temp, job, bookmarked_jobs, uow, applications_data)

            if check_profile_completion['unlock_smart_jobs']:
                preferences_match = _update_smart_jobs(payload, temp, job, skills_list, job_recommendations,
                                                       check_profile_completion, uow, True, candidate_preferences,
                                                       candidate_details)

            temp['status'] = 'available'
            del temp['card_details']['hot_job']
            del temp['card_details']['primary_skills']
            del temp['card_details']['secondary_skills']
            del temp['card_details']['additional_skills']
            del temp['card_details']['grade_id']
            del temp['card_details']['role_id']
            del temp['card_details']['account_id']
            del temp['card_details']['resource_manager_id']
            complete_job_results.append(temp)
    except Exception as e:
        print(e)
        pass
    _sort_recommended_job(payload, check_profile_completion, complete_job_results)
    if complete_job_results:
        if auto_suggestion_off:
            return {
                'response': True,
                'smart_jobs': check_profile_completion['unlock_smart_jobs'],
                'total_results_count': len(job_recommendations) if ds_flag else total_results_count,
                'results': complete_job_results, # complete_job_results[0:end_length]
                'message': 'auto suggestion filter off',
                'ds_recommendation_enabled' : ds_recommendation_enabled,
                'ds_recommended_jobs_count' : ds_recommended_jobs_count
            }
        end_limit = eval(str(payload['pg_no'])) * eval(str(PAGE_LIMIT))
        start = end_limit - eval(str(PAGE_LIMIT))
        end = end_limit if len(complete_job_results) >= end_limit else len(complete_job_results)
        # when toggles are off we query only 20 jobs from elastic at a time hence the below logic
        if not ds_flag:
            start = 0
            end = PAGE_LIMIT
        return {
            'response': True,
            'smart_jobs': check_profile_completion['unlock_smart_jobs'],
            'total_results_count': len(job_recommendations) if ds_flag else total_results_count,
            'results': complete_job_results[start:end], # complete_job_results[0:end_length],
            'ds_recommendation_enabled': ds_recommendation_enabled,
            'ds_recommended_jobs_count': ds_recommended_jobs_count
        }
    else:
        if not ds_flag:
            if payload.get("pg_no", 0) == 1:
                return {'response': False, 'message': 'No Results Found'}
            else:
                return {'response': False, 'message': 'No more Results'}
        else:
            if payload.get("pg_no", 0) == 1 and len(applied_jobs):
                return {'response': False, 'message': 'You have Applied/Expressed interest to all the matching jobs'}
            else:
                return {'response': False, 'message': 'Uh oh! We could not find any matching jobs'}


def get_filters_by_query(payload, uow: PathfinderSQLUoW, group_sbu_check: False, exclude_expired_job: bool):
    tenants = app.config['ETC'].get('tenants_require_soft_delete', []) if app.config['APP_MODE'] != 'dev' \
        else eval(app.config['ETC'].get('tenants_require_soft_delete', []))
    tenant_id = payload['tenant_id']
    with uow:
        keyword = str(payload.get("keyword", "")).lower()
        active_filter = payload.get("active")
        applied_filters = [filter_["filter_id"] for filter_ in payload.get("standard_filters")]
        standard_filters = {filter_["filter_id"]:filter_["value"] for filter_ in payload.get("standard_filters")}
        all_filters_key = ["grade",  "account", "job_title", "hiring_manager", "department", "function", "experience",
                           "job_id", "job_after_date", "sub_grade","location", "group_sbu"]

        smart_job_filters_list = {}
        for itm in payload.get("smart_job_filters"):
            if str(itm["value"]) == "Y":
                smart_job_filters_list[itm["filter_id"]] = True
            else:
                smart_job_filters_list[itm["filter_id"]] = False


        # if active_filter:
        jobs_list = list(uow.session.execute(
            "SELECT job_id FROM job"
        ))

        jobs_ids_list_after_rules = []
        if len(jobs_list) > 0:
            from service_layer.controllers.rules_controller import RulesController
            jobs_list_for_recommendations = [job.job_id for job in jobs_list]
            jobs_list = jobs_list_for_recommendations
            rules_services = RulesController()
            rules_engine_job_response_list = rules_services.get_filtered_jobs_list_for_recommendation(
                                                        list(jobs_list),
                                                        candidate_id = payload['candidate_id'],
                                                        results_size = len(jobs_list),
                                                        source_fields = [],
                                                        tenant_id= payload['tenant_id']
                                                        )

        applied_jobs, interested_jobs, closed_jobs, pending_approval_jobs, approval_rejected_jobs, job_negative_feedbacks, \
        job_feedbacks_dict, expired_jobs = _get_applied_interested_approved_rejected_negative_feedback_job_ids( \
            payload["tenant_id"], payload['candidate_id'], uow)

        # =======excluded jobs ============
        job_lists_to_exclude = []
        for jb in jobs_ids_list_after_rules:
            job_lists_to_exclude.append((jb))

        if applied_jobs:
            for w in applied_jobs:
                job_lists_to_exclude.append(w)
        if interested_jobs:
            for w in interested_jobs:
                job_lists_to_exclude.append(w)
        if pending_approval_jobs:
            for w in pending_approval_jobs:
                job_lists_to_exclude.append(w)
        if approval_rejected_jobs:
            for w in approval_rejected_jobs:
                job_lists_to_exclude.append(w)
        if job_negative_feedbacks:
            for w in job_negative_feedbacks:
                job_lists_to_exclude.append(w)
        if exclude_expired_job and expired_jobs:
            for w in expired_jobs:
                job_lists_to_exclude.append(w)
        tmp = ','.join("'{0}'".format(w) for w in job_lists_to_exclude)
        job_exclude_query = ""
        if tmp != '':
            job_exclude_query = f' and jb.job_id not in ({tmp})'

        #----- filter list init -----
        grade_list = []
        account_list = []
        title_list = []
        hm_list = []
        dept_list = []
        function_list = []
        exp_list = []
        job_id_list = []
        job_after_list = []
        sub_grade_list = []
        location_list = []
        group_sbu_list = []

        if len(applied_filters) == 0:

            if active_filter == "grade":
                base_query = f"""select distinct jb.grade_id, gr.grade_code from job jb
                                join grade gr on jb.grade_id = gr.id
                                where gr.grade_code ilike '%{keyword}%'
                             """
                base_query = base_query + job_exclude_query
                g_results = uow.session.execute(base_query).all()
                for rec in g_results:
                    final_rec = {"id": str(rec[0]),
                                 "name": rec[1]}
                    grade_list.append(final_rec)

            if active_filter == "account":
                base_query = f"""select distinct ac.id, ac.account_name, ac.account_id from job jb
                                 join account ac on jb.account_id = ac.id
                                 where ac.account_name ilike '%{keyword}%'
                                """
                base_query = base_query + job_exclude_query
                acc_results = uow.session.execute(base_query).all()
                for rec in acc_results:
                    final_rec = {"account_id": str(rec[2]),
                                 "id": str(rec[0]),
                                 "name": rec[1]}
                    account_list.append(final_rec)

            if active_filter == "hiring_manager":
                base_query = f"""select distinct jb.hiring_manager_id, cnd.first_name, cnd.last_name from job jb
                                 join candidate cnd on jb.hiring_manager_id = cnd.candidate_id
                                 where cnd.first_name ilike '%{keyword}%' or cnd.last_name ilike '%{keyword}%'
                                """
                base_query = base_query + job_exclude_query
                hm_results = uow.session.execute(base_query).all()
                for rec in hm_results:
                    full_name = rec[1] + " " + rec[2]
                    final_rec = {"id": str(rec[0]),
                                 "name": full_name}
                    hm_list.append(final_rec)

            if active_filter == "function":
                base_query = f"""select distinct jb.function_id, fc.function_name from job jb
                                 join function fc on jb.function_id = fc.id
                                 where fc.function_name ilike '%{keyword}%' 
                                """
                base_query = base_query + job_exclude_query
                func_results = uow.session.execute(base_query).all()
                for rec in func_results:
                    final_rec = {"id": str(rec[0]),
                                 "name": rec[1]}
                    function_list.append(final_rec)

            if active_filter == "department":
                base_query = f"""select distinct jb.department_id, dpt.name from job jb
                                 join department dpt on jb.department_id = dpt.id
                                 where dpt.name ilike '%{keyword}%'
                                """
                base_query = base_query + job_exclude_query
                dept_results = uow.session.execute(base_query).all()
                for rec in dept_results:
                    final_rec = {"id": str(rec[0]),
                                 "name": rec[1]}
                    dept_list.append(final_rec)

            if active_filter == "sub_grade":
                base_query = f"""select distinct jb.sub_grade_id, sg.sub_grade_code from job jb
                                  join sub_grade sg on jb.sub_grade_id = sg.id
                                  where sg.sub_grade_code ilike'%{keyword}%'
                            """
                base_query = base_query + job_exclude_query
                sg_results = uow.session.execute(base_query).all()
                for rec in sg_results:
                    final_rec = {"id": str(rec[0]),
                                 "name": rec[1]}
                    sub_grade_list.append(final_rec)

            if active_filter == "location":
                if tenant_id in tenants:
                    base_query = f"""select distinct loc.city, loc.state, loc.country, jb.location_id from job jb
                                join location loc on jb.location_id = loc.id
                                where loc.is_active is not false and loc.city ilike '{keyword}%' or loc.state ilike '{keyword}%' or loc.country ilike '{keyword}%'    
                                """
                else:
                    base_query = f"""select distinct loc.city, loc.state, loc.country, jb.location_id from job jb
                                     join location loc on jb.location_id = loc.id
                                     where loc.city ilike '{keyword}%' or loc.state ilike '{keyword}%' or loc.country ilike '{keyword}%'    
                                     """
                base_query = base_query + job_exclude_query
                loc_results = uow.session.execute(base_query).all()
                for rec in loc_results:
                    name = rec[0] + " | " + rec[1] + " | " + rec[2]
                    final_rec = {"id": str(rec[3]),
                                 "name": name}
                    location_list.append(final_rec)

            if active_filter == "job_title":
                base_query = f"""select distinct title from job jb where title ilike '%{keyword}%'"""
                base_query = base_query + job_exclude_query
                title_results = uow.session.execute(base_query).all()
                for rec in title_results:
                    title_list.append(rec[0])

            if active_filter == "experience":
                base_query = f"""select distinct experience_lower, experience_upper from job jb
                                where CAST(experience_lower AS VARCHAR) ilike '%{keyword}%' or CAST(experience_upper AS VARCHAR) ilike '%{keyword}%'
                             """
                base_query = base_query + job_exclude_query
                exp_results = uow.session.execute(base_query).all()
                for rec in exp_results:
                    exp = f"{rec[0]}years-{rec[1]}years"
                    # final_rec = {"experience": exp}
                    exp_list.append(exp)

            if active_filter == "job_after_date":
                base_query = f"""select distinct start_date from job jb where  CAST(start_date AS VARCHAR) ilike '%{keyword}%' """
                base_query = base_query + job_exclude_query
                date_results = uow.session.execute(base_query).all()
                for rec in date_results:
                    final_rec = {"start_date": str(rec[0]) }
                    job_after_list.append(final_rec)

            if active_filter == "job_id":
                base_query = f"""select distinct job_id from job jb where job_id ilike '%{keyword}%'"""
                base_query = base_query + job_exclude_query
                id_result = uow.session.execute(base_query).all()
                for rec in id_result:
                    job_id_list.append(rec[0])
            if group_sbu_check:
                if active_filter == "group_sbu":
                    base_query = f"""select distinct jb.grp_sbu_id, gs.group_sbu_name from job_custom jb
                                                  join group_sbu gs on jb.grp_sbu_id = gs.group_sbu_id
                                                  where gs.group_sbu_name ilike'%{keyword}%' """
                    base_query = base_query + job_exclude_query
                    sbu_result = uow.session.execute(base_query).all()
                    for rec in sbu_result:
                        final_rec = {"id": str(rec[0]),
                                     "name": rec[1]}
                        group_sbu_list.append(final_rec)

        else:
            column_query = []
            join_query = []
            where_clause = []
            for filter_key in all_filters_key:
                value = standard_filters.get(filter_key)
                if filter_key == "grade":
                    column_query = column_query + ['jb.grade_id','gr.grade_code']
                    join_query.append('left join grade gr on jb.grade_id = gr.id')
                    if filter_key in applied_filters:
                        where_clause.append(f"gr.grade_code = '{value}'")
                    if active_filter == "grade":
                        where_clause.append(f"gr.grade_code ilike '%{keyword}%'")

                if filter_key == "account":
                    column_query = column_query + ['ac.id as ac_id', 'ac.account_name', 'ac.account_id']
                    join_query.append('left join account ac on jb.account_id = ac.id')
                    if filter_key in applied_filters:
                        where_clause.append(f"ac.id = '{value}'")
                    if active_filter == "account":
                        where_clause.append(f"ac.account_name ilike '%{keyword}%'")

                if filter_key == "hiring_manager":
                    column_query = column_query + ['jb.hiring_manager_id', 'cnd.first_name', 'cnd.last_name']
                    join_query.append('left join candidate cnd on jb.hiring_manager_id = cnd.candidate_id')
                    if filter_key in applied_filters:
                        where_clause.append(f"jb.hiring_manager_id = '{value}'")
                    if active_filter == "hiring_manager":
                        where_clause.append(f"(cnd.first_name ilike '%{keyword}%' or cnd.last_name ilike '%{keyword}%')")

                if filter_key == "function":
                    column_query = column_query + ['jb.function_id', 'fc.function_name']
                    join_query.append('left join function fc on jb.function_id = fc.id')
                    if filter_key in applied_filters:
                        where_clause.append(f"fc.function_name = '{value}'")
                    if active_filter == "function":
                        where_clause.append(f"fc.function_name ilike '%{keyword}%'")

                if filter_key == "sub_grade":
                    column_query = column_query + ['jb.sub_grade_id', 'sg.sub_grade_code']
                    join_query.append('left join sub_grade sg on jb.sub_grade_id = sg.id')
                    if filter_key in applied_filters:
                        where_clause.append(f"sg.sub_grade_code = '{value}'")
                    if active_filter == "sub_grade":
                        where_clause.append(f"sg.sub_grade_code ilike '%{keyword}%'")

                if filter_key == "department":
                    column_query = column_query + ['jb.department_id', 'dpt.name']
                    join_query.append('left join department dpt on jb.department_id = dpt.id')
                    if filter_key in applied_filters:
                        where_clause.append(f"jb.department_id = '{value}'")
                    if active_filter == "department":
                        where_clause.append(f"jb.department_id ilike '%{keyword}%'")

                if filter_key == "location":
                    column_query = column_query + ['loc.city', 'loc.state', 'loc.country', 'jb.location_id']
                    join_query.append('left join location loc on jb.location_id = loc.id')
                    # where_clause.append(f"jb.location_id = '{value}'")
                    if payload.get("location") != "" and "|" in payload.get("location"):
                        city, state, country = str(payload.get("location")).split("|")
                        where_clause.append(f"loc.city ilike '{city.strip()}%' and loc.state ilike '{state.strip()}%' and loc.country ilike '{country.strip()}%' ")
                    if active_filter == "location":
                        where_clause.append(f"(loc.city ilike '{keyword}%' or loc.state ilike '{keyword}%' or loc.country ilike '{keyword}%')")

                if filter_key == "job_title":
                    column_query = column_query + ['jb.title']
                    if filter_key in applied_filters:
                        where_clause.append(f"jb.title = '{value}'")
                    if active_filter == "job_title":
                        where_clause.append(f"jb.title ilike '%{keyword}%'")

                if filter_key == "experience":
                    column_query = column_query + ['jb.experience_lower', 'jb.experience_upper']
                    if filter_key in applied_filters:
                        lower, upper = str(value).split("-")
                        where_clause.append(f"(jb.experience_lower = '{lower}' or jb.experience_upper = '{upper}')")
                    if active_filter == "experience":
                        where_clause.append(f"CAST(jb.experience_lower AS VARCHAR) ilike '%{keyword}%' "
                                            f"or CAST(jb.experience_upper AS VARCHAR) ilike '%{keyword}%'")

                if filter_key == "job_after_date":
                    column_query = column_query + ['jb.start_date', 'jb.end_date']
                    if filter_key in applied_filters:
                        where_clause.append(f"jb.start_date = '{value}'")
                    if active_filter == "job_after_date":
                        where_clause.append(f"CAST(jb.start_date AS VARCHAR) ilike '%{keyword}%'")

                if filter_key == "job_id":
                    column_query = column_query + ['jb.job_id']
                    if filter_key in applied_filters:
                        where_clause.append(f"jb.job_id = '{value}'")
                    if active_filter == "job_id":
                        where_clause.append(f"jb.job_id ilike '%{keyword}%'")
                if group_sbu_check:
                    if filter_key == "group_sbu":
                        column_query = column_query + ['jbc.grp_sbu_id', 'gs.group_sbu_name']
                        join_query.append('LEFT JOIN job_custom jbc ON jb.job_id = jbc.job_id')
                        join_query.append('LEFT JOIN group_sbu gs ON jbc.grp_sbu_id = gs.group_sbu_id')
                        if filter_key in applied_filters:
                            where_clause.append(f"gs.group_sbu_name = '{value}'")
                        if active_filter == "group_sbu":
                            where_clause.append(f"gs.group_sbu_name ilike '%{keyword}%'")

            final_query = f'select {",".join(column_query)} from job jb {" ".join(join_query)} where {" and ".join(where_clause)}'
            if job_exclude_query:
                final_query = final_query + job_exclude_query

            db_results = list(uow.session.execute(final_query))

            for rec in db_results:
                rec = dict(rec)
                if rec["grade_id"] and rec["grade_code"]:
                    grade_list.append({'id': str(rec["grade_id"]),
                                       'name': rec["grade_code"]})
                if rec["account_id"] and rec["ac_id"] and rec["account_name"]:
                    account_list.append({"account_id": str(rec["account_id"]),
                                         "id": str(rec["ac_id"]),
                                         "name": rec["account_name"]})
                if rec["first_name"] and rec["last_name"]:
                    full_name = rec["first_name"] + " " + rec["last_name"]
                    hm_list.append({"id": str(rec["hiring_manager_id"]),
                                    "name": full_name})
                if rec["function_id"] and rec["function_name"]:
                    function_list.append({"id": str(rec["function_id"]),
                                          "name": rec["function_name"]})
                if rec["department_id"] and rec["name"]:
                    dept_list.append({"id": str(rec["department_id"]),
                                      "name": rec["name"]})
                if rec["sub_grade_id"] and rec["sub_grade_code"]:
                    sub_grade_list.append({"id": str(rec["sub_grade_id"]),
                                           "name": rec["sub_grade_code"]})
                if rec["title"]:
                    title_list.append(rec["title"])
                if rec["experience_lower"] and rec["experience_upper"]:
                    exp = f'{rec["experience_lower"]}years-{rec["experience_upper"]}years'
                    exp_list.append(exp)
                if rec["start_date"]:
                    job_after_list.append({"start_date": str(rec["start_date"])})
                if rec["job_id"]:
                    job_id_list.append(rec["job_id"])
                if rec.get("city") or rec.get("state") or rec.get("country"):
                    name = rec.get("city") + " | " +rec.get("state") + " | "+ rec.get("country")
                    final_rec = {"id": str(rec["location_id"]),
                                 "name": name}
                    location_list.append(final_rec)
                if group_sbu_check:
                    if rec["grp_sbu_id"] and rec["group_sbu_name"]:
                        group_sbu_list.append({"id": str(rec["grp_sbu_id"]),
                                               "name": rec["group_sbu_name"]})
        response = {
            'grade': [dict(s) for s in set(frozenset(d.items()) for d in grade_list)],
            'account': [dict(s) for s in set(frozenset(d.items()) for d in account_list)],
            'job_title': list(set(title_list)),
            'hiring_manager': [dict(s) for s in set(frozenset(d.items()) for d in hm_list)],
            'department': [dict(s) for s in set(frozenset(d.items()) for d in dept_list)],
            'function': [dict(s) for s in set(frozenset(d.items()) for d in function_list)],
            'experience': list(set(exp_list)),
            'job_id': list(set(job_id_list)),
            'job_after_date': [dict(s) for s in set(frozenset(d.items()) for d in job_after_list)],
            'sub_grade': [dict(s) for s in set(frozenset(d.items()) for d in sub_grade_list)],
            'location': [dict(s) for s in set(frozenset(d.items()) for d in location_list)]
        }
        if group_sbu_check:
            response["group_sbu"] = [dict(s) for s in set(frozenset(d.items()) for d in group_sbu_list)]
        return response



def get_all_result_filters(payload, uow: PathfinderSQLUoW):
    with uow:
        keyword = str(payload.get("keyword", "")).lower()
        active_filter = payload.get("active")
        applied_filters = [filter_["filter_id"] for filter_ in payload.get("standard_filters")]
        all_filters_key = ["grade",  "account", "job_title", "hiring_manager", "department", "function", "experience",
                           "job_id", "job_after_date", "sub_grade"]

        #----- Remove Applied filters --------
        for filter_ in applied_filters:
            all_filters_key.remove(filter_)

        if active_filter == "location":
            all_filters_key.append("location")

        final_filters = all_filters_key
       #----- filter list init -----
        grade_list = []
        account_list = []
        title_list = []
        hm_list = []
        dept_list = []
        function_list = []
        exp_list = []
        job_id_list = []
        job_after_list = []
        sub_grade_list = []
        location_list = []

        #---------------------
        for filter_key in final_filters:
            #-- grade filter ---
            if filter_key == "grade":
                for rec in payload.get("results"):
                    g_results = uow.session.execute(
                        "SELECT grade_id FROM job"
                        " WHERE job_id = :job_id",
                        dict(job_id=rec["job_id"])
                    ).first()
                    if g_results.grade_id:
                        grade_id = g_results.grade_id
                        grade_results = uow.session.execute(
                            "SELECT id, grade_code FROM grade"
                            " WHERE id = :grade_id",
                            dict(grade_id=grade_id)
                        ).first()
                    grade_code = grade_results.grade_code
                    grade_id = grade_results.id
                    if len(keyword.strip()) > 0:
                        if keyword in str(grade_code).lower():
                            final_rec = {"id": str(grade_id),
                                         "name": grade_code}
                            grade_list.append(final_rec)

            #--- account filter ---
            if filter_key == "account":
                for rec in payload.get("results"):
                    acc_results = uow.session.execute(
                        "SELECT account_id FROM job"
                        " WHERE job_id = :job_id",
                        dict(job_id=rec["job_id"])
                    ).first()
                    if acc_results.account_id:
                        account_id = acc_results.account_id
                        account_results = uow.session.execute(
                            "SELECT id, account_id, account_name FROM account"
                            " WHERE id = :account_id",
                            dict(account_id=account_id)
                        ).first()

                        account_id = account_results.account_id
                        id = account_results.id
                        name = account_results.account_name

                    if len(keyword.strip()) > 0:
                        if keyword in str(name).lower():
                            final_rec = {"account_id": str(account_id),
                                         "id": str(id),
                                         "name": name}
                            account_list.append(final_rec)

            # ---- job_title ---
            if filter_key == "job_title":
                for rec in payload.get("results"):
                    value = rec["card_details"]["job_title"]
                    if len(keyword.strip()) > 0:
                        if keyword in str(value).lower():
                            title_list.append(value)

            # ---- hiring_manager ---
            if filter_key == "hiring_manager":
                for rec in payload.get("results"):
                    hm_results = uow.session.execute(
                        "SELECT hiring_manager_id FROM job"
                        " WHERE job_id = :job_id",
                        dict(job_id=rec["job_id"])
                    ).first()
                    if hm_results.hiring_manager_id:
                        candidate_id = hm_results.hiring_manager_id
                        lm_results = uow.session.execute(
                            "SELECT first_name, last_name FROM candidate"
                            " WHERE candidate_id = :candidate_id",
                            dict(candidate_id=candidate_id)
                        ).first()

                        full_name = lm_results.first_name + " " + lm_results.last_name
                        value = full_name
                        if len(keyword.strip()) > 0:
                            if keyword in str(value).lower():
                                final_rec = {"id": candidate_id,
                                             "name": full_name}
                                hm_list.append(final_rec)

            # ---- dapartment ----
            if filter_key == "department":
                for rec in payload.get("results"):
                    #------ query one -----
                    dept_results = uow.session.execute(
                        "SELECT department_id FROM job"
                        " WHERE job_id = :job_id",
                        dict(job_id=rec["job_id"])
                    ).first()

                    #--- validate and query -----
                    if dept_results.department_id:
                        department_id = dept_results.department_id
                        dep_results = uow.session.execute(
                            "SELECT name FROM department"
                            " WHERE id = :department_id",
                            dict(id=department_id)
                        ).first()

                        value = dep_results.name
                        if len(keyword.strip()) > 0:
                            if keyword in str(value).lower():
                                final_rec = {"id": department_id,
                                             "name": dep_results.name}
                                dept_list.append(final_rec)
            # ---- function ---
            if filter_key == "function":
                for rec in payload.get("results"):
                    func_results = uow.session.execute(
                        "SELECT function_id FROM job"
                        " WHERE job_id = :job_id",
                        dict(job_id=rec["job_id"])
                    ).first()
                    if func_results.function_id:
                        function_id = str(func_results.function_id)
                        function_results = uow.session.execute(
                            "SELECT function_name, short_name FROM function"
                            " WHERE id::text = :function_id",
                            dict(function_id=function_id)
                        ).first()

                        function_name = function_results.function_name
                        # short_name = function_results.short_name
                        if len(keyword.strip()) > 0:
                            if keyword in str(function_name).lower():
                                final_rec = {"id": function_id,
                                             "name": function_results.function_name}
                                function_list.append(final_rec)

            # ---- experience ---
            if filter_key == "experience":
                for rec in payload.get("results"):
                    lower = rec["card_details"].get("experience_lower",0)
                    upper = rec["card_details"].get("experience_upper",0)
                    if lower >= 0 or upper >= 0:
                        # experience_range = str(lower) +"years"+"-" + str(upper)
                        experience_range = f"{lower}years-{upper}years"
                        if experience_range not in exp_list:
                            exp_list.append(experience_range)

            # ---- job_id ---
            if filter_key == "job_id":
                for rec in payload.get("results"):
                    value = rec["job_id"]
                    if len(keyword) > 0:
                        if keyword in str(value).lower():
                            job_id_list.append(rec["job_id"])

            # ---- job_after_date ---
            if filter_key == "job_after_date":
                for rec in payload.get("results"):
                    date_results = uow.session.execute(
                        "SELECT start_date, end_date FROM job"
                        " WHERE job_id = :job_id",
                        dict(job_id=rec["job_id"])
                    ).first()
                    start_date = date_results.start_date
                    end_date = date_results.end_date
                    if len(keyword.strip()) > 0:
                        if keyword in str(start_date).lower() or keyword in str(end_date).lower():
                            final_rec = {"start_date": str(date_results.start_date),
                                         "end_date": str(date_results.end_date)}
                            job_after_list.append(final_rec)

            # ---- sub_grade ----
            if filter_key == "sub_grade":
                for rec in payload.get("results"):
                    sub_grade_results = uow.session.execute(
                        "SELECT sub_grade_id FROM job"
                        " WHERE job_id = :job_id",
                        dict(job_id=rec["job_id"])
                    ).first()
                    if sub_grade_results.sub_grade_id:
                        sub_grade_id = sub_grade_results.sub_grade_id
                        s_grade_results = uow.session.execute(
                            "SELECT grade_id, sub_grade_code FROM sub_grade"
                            " WHERE id = :sub_grade_id",
                            dict(sub_grade_id=sub_grade_id)
                        ).first()

                        grade_id = s_grade_results.grade_id
                        sub_grade_code = s_grade_results.sub_grade_code
                        if len(keyword.strip()) > 0:
                            if keyword in str(sub_grade_code).lower():
                                final_rec = {"id": str(sub_grade_id),
                                             "name": s_grade_results.sub_grade_code}
                                sub_grade_list.append(final_rec)
            # ---- location ----
            if filter_key == "location":
                for rec in payload.get("results"):
                    location_results = uow.session.execute(
                        "SELECT location_id FROM job"
                        " WHERE job_id = :job_id",
                        dict(job_id=rec["job_id"])
                    ).first()
                    if location_results.location_id:
                        location_id = str(location_results.location_id)
                        loc_results = uow.session.execute(
                            "SELECT city, country FROM location"
                            " WHERE id::text = :location_id",
                            dict(location_id=location_id)
                        ).first()

                        city = loc_results.city
                        country = loc_results.country
                        name = city + " | " + country
                        if len(keyword.strip()) > 0:
                            if keyword in str(city).lower() or keyword in str(country).lower():
                                final_rec = {"id": str(location_id),
                                             "name": name}

                            location_list.append(final_rec)

        response = {
                'grade': [dict(s) for s in set(frozenset(d.items()) for d in grade_list)],
                'account': [dict(s) for s in set(frozenset(d.items()) for d in account_list)],
                'job_title': list(set(title_list)),
                'hiring_manager': [dict(s) for s in set(frozenset(d.items()) for d in hm_list)],
                'department': [dict(s) for s in set(frozenset(d.items()) for d in dept_list)],
                'function': [dict(s) for s in set(frozenset(d.items()) for d in function_list)],
                'experience': list(set(exp_list)),
                'job_id': list(set(job_id_list)),
                'job_after_date': [dict(s) for s in set(frozenset(d.items()) for d in job_after_list)],
                'sub_grade': [dict(s) for s in set(frozenset(d.items()) for d in sub_grade_list)],
                'location': [dict(s) for s in set(frozenset(d.items()) for d in location_list)]
                }

        return response


def get_recommendation_based_on_filter(filters: dict, ds_services: DSController, uow: PathfinderSQLUoW,
                                       rules_services: RulesController, tenant_id: str):
    check_profile_completion = get_profile_completion_by_candidate_id(filters['candidate_id'], uow)
    filters_obj = FiltersController()
    with uow:
        standard_filters_list = []
        smart_job_filters_list = []
        if filters.get('standard_filters', False) is not False:
            standard_filters_list = filters_obj.prepare_standard_filters_list(filters['standard_filters'], uow)
        if len(filters['smart_job_filters']) > 0:
            smart_job_filters_list = filters_obj.prepare_smartjob_filters_list(
                filters['candidate_id'],
                filters['smart_job_filters'],
                uow
            )

        check_applied_jobs = list(uow.session.execute(
            "SELECT job_id FROM applications WHERE candidate_id = :candidate_id AND application_status = 'applied'",
            dict(candidate_id=filters['candidate_id'])
        ))
        applied_jobs = []
        if len(check_applied_jobs) > 0:
            applied_jobs = [job.job_id for job in check_applied_jobs]

        check_interested_jobs = list(uow.session.execute(
            "SELECT job_id FROM express_interest WHERE candidate_id = :candidate_id",
            dict(candidate_id=filters['candidate_id'])
        ))
        interested_jobs = []
        if len(check_interested_jobs) > 0:
            interested_jobs = [int_job.job_id for int_job in check_interested_jobs]

        fetch_bookmark = list(uow.session.execute(
            "SELECT CAST(id AS VARCHAR) AS bookmark_id, job_id from bookmark where candidate_id = :candidate_id",
            dict(candidate_id=filters['candidate_id'])
        ))
        bookmarked_jobs = {}
        if len(fetch_bookmark) > 0:
            for bookmark in fetch_bookmark:
                bookmarked_jobs[str(bookmark[1])] = {'bookmarked': True, 'bookmark_id': bookmark[0]}

        skills_list = []
        fetch_candidate_skills = list(uow.session.execute(
            "SELECT name FROM skill WHERE candidate_id = :candidate_id",
            dict(candidate_id=filters['candidate_id'])
        ))
        if len(fetch_candidate_skills) > 0:
            for skill in fetch_candidate_skills:
                skills_list.append(str(skill.name).lower())

        # Preferences Fetch
        role_list = []
        grade_list = []
        location_list = []
        skills_pref_list = []
        account_list = []
        manager_list = []
        titles_list = []
        if check_profile_completion['unlock_smart_jobs']:
            fetch_preferences = uow.session.execute(
                "SELECT CAST(id AS VARCHAR) AS preferences_id FROM preferences WHERE candidate_id = :candidate_id",
                dict(candidate_id=filters['candidate_id'])
            ).first()
            if fetch_preferences is not None:
                fetch_role_preference = list(uow.session.execute(
                    "SELECT CAST(role_id AS VARCHAR) AS role_id FROM role_preferences WHERE preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))
                if len(fetch_role_preference) > 0:
                    for role in fetch_role_preference:
                        role_list.append(role.role_id)

                fetch_grade_preference = list(uow.session.execute(
                    "SELECT CAST(grade_id AS VARCHAR) AS grade_id FROM grade_preferences WHERE"
                    " preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))
                if len(fetch_grade_preference) > 0:
                    for grade in fetch_grade_preference:
                        grade_list.append(grade.grade_id)

                fetch_location_preference = list(uow.session.execute(
                    "SELECT CAST(location_id AS VARCHAR) AS location_id FROM location_preferences WHERE"
                    " preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))
                if len(fetch_location_preference) > 0:
                    for location in fetch_location_preference:
                        location_list.append(location.location_id)

                fetch_skill_preference = list(uow.session.execute(
                    "SELECT skill_name FROM skill_preferences WHERE preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))
                if len(fetch_skill_preference) > 0:
                    for skill in fetch_skill_preference:
                        skills_pref_list.append(skill.skill_name)

                fetch_account_preference = list(uow.session.execute(
                    "SELECT CAST(account_id AS VARCHAR) AS account_id FROM account_preferences"
                    " WHERE preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))

                if len(fetch_account_preference) > 0:
                    for account in fetch_account_preference:
                        account_list.append(account.account_id)

                fetch_manager_preference = list(uow.session.execute(
                    "SELECT CAST(manager_id AS VARCHAR) AS manager_id FROM manager_preferences"
                    " WHERE preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))

                if len(fetch_manager_preference) > 0:
                    for manager in fetch_manager_preference:
                        manager_list.append(manager.manager_id)

                fetch_title_preferences = list(uow.session.execute(
                    "SELECT title FROM title_preferences WHERE preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))
                if len(fetch_title_preferences) > 0:
                    for title in fetch_title_preferences:
                        titles_list.append(str(title.title).strip().lower())

        # rollbar.report_message('standard', extra_data=standard_filters_list)
        # rollbar.report_message('smart', extra_data=smart_job_filters_list)
        query = filters_obj.prepare_filter_query(standard_filters_list, smart_job_filters_list, [])
        if query[-5:] != 'WHERE' and query[-5:] != 'AND (':
            query += " LIMIT 500"
        else:
            query = query[:-5]
            query += " LIMIT 500"
        # rollbar.report_message(query)
        if query is not False:
            results = list(uow.session.execute(query))
            # rollbar.report_message('Count after filter: ' + str(len(results)))
            if len(results) > 0:
                # results = [dict(r) for r in results]
                job_recommendations = {}
                jobs_list_for_recommendations = [str(job.job_id) for job in results]

                rules_engine_job_response_list = rules_services.get_filtered_jobs_list_for_recommendation(
                    jobs_list_for_recommendations,
                    candidate_id=filters['candidate_id'],
                    results_size=len(jobs_list_for_recommendations),
                    source_fields=[],
                    tenant_id=tenant_id
                )
                if isinstance(rules_engine_job_response_list, dict) and rules_engine_job_response_list[
                    'response'] is False:
                    return {'response': False, 'message': 'Rules Application Failure'}

                rules_engine_job_response_dict = {}
                for job in rules_engine_job_response_list['results']:
                    if job['can_apply'] is True:
                        rules_engine_job_response_dict[job['job_id']] = {'can_apply': job['can_apply']
                            , 'messages': job['messages']}
                    else:
                        rules_engine_job_response_dict[job['job_id']] = {'can_apply': job['can_apply'],
                                                                         'express_interest': True
                            , 'messages': job['messages']}

                jobs_ids_list_after_rules = manage_job_id_tenant_specific_for_ds(
                                            rules_engine_job_response_list['results'])

                # rollbar.report_message('job codes', extra_data={'job_codes': jobs_list_for_recommendations})

                recommendations = ds_services.fetch_job_recommendations(
                    filters['candidate_id'],
                    jobs_ids_list_after_rules
                )

                if recommendations['response'] and recommendations.get('results', False) is not False \
                        and len(recommendations['results']) > 0:
                    # rollbar.report_message('Recommendations Count: ' + str(len(recommendations['results'])))
                    recommendations['results'] = manage_job_id_tenant_specific_for_ds(recommendations['results'], True)
                    for recommendation in recommendations['results']:
                        job_recommendations[recommendation['job_id']] = recommendation['rank']

                complete_job_results = []
                today = datetime.date(datetime.today())

                results = [dict(result) for result in results]
                for job in results:
                    if (job_recommendations.get(job['job_id'], False) is not False or len(smart_job_filters_list) == 0 ) and rules_engine_job_response_dict.get(job['job_id'], False) is not False:
                        print("1 \n" )
                        temp = {
                            'job_id': job['job_id'],
                            'card_details': job,
                            'job_feedback': {
                                'action_performed': False,
                                'preferred': False
                            },
                            'smart_jobs_features': {}
                        }

                        temp['messages'] = rules_engine_job_response_dict[job['job_id']]['messages']
                        temp['can_apply'] = rules_engine_job_response_dict[job['job_id']]['can_apply']

                        if rules_engine_job_response_dict[job['job_id']].get('express_interest', False) is not False:
                            temp['express_interest'] = rules_engine_job_response_dict[job['job_id']]['express_interest']

                        job_feedback = uow.session.execute(
                            'SELECT preferred FROM job_feedback WHERE job_id = :job_id AND candidate_id = :candidate_id',
                            dict(job_id=job['job_id'], candidate_id=filters['candidate_id'])
                        ).first()
                        if job_feedback is not None:
                            temp['job_feedback']['action_performed'] = True
                            # if feedback is negative, then it will be removed from recommendations list
                            if job_feedback.preferred:
                                temp['job_feedback']['preferred'] = job_feedback.preferred
                            else:
                                continue

                        applicants = uow.session.execute(
                            "SELECT count(job_id) AS applicants_count FROM applications WHERE job_id = :job_id",
                            dict(job_id=job['job_id'])
                        ).first()
                        applicants_count = applicants.applicants_count
                        if applicants is None:
                            temp['card_details']['applicants_count'] = 0
                        else:
                            temp['card_details']['applicants_count'] = applicants_count

                        pending_approval_jobs = []
                        if tenant_id == "pathfinder-hcl":

                            pending_approval = list(uow.session.execute(
                                "SELECT job_id FROM candidate_application_custom WHERE candidate_id = :candidate_id AND application_status = 'approval_pending'",
                                dict(candidate_id=filters['candidate_id'])
                            ))
                            pending_approval_jobs = [job[0] for job in pending_approval]

                        approval_rejected_jobs =[]
                        if tenant_id == "pathfinder-hcl":
                            approval_rejected_jobs = list(uow.session.execute(
                                "SELECT job_id FROM candidate_application_custom WHERE candidate_id = :candidate_id AND application_status = 'rejected'",
                                dict(candidate_id=filters['candidate_id'])
                            ))
                            approval_rejected_jobs = [job[0] for job in approval_rejected_jobs]

                        if job['job_id'] in applied_jobs:
                            temp['status'] = 'applied'
                        elif job['job_id'] in interested_jobs:
                            temp['status'] = 'interested'
                        elif job['job_id'] in pending_approval_jobs:
                            temp['status'] = 'Approval Pending'
                            temp['can_apply'] = False
                        elif job['job_id'] in approval_rejected_jobs:
                            temp['status'] = 'Approval Rejected'
                            temp['can_apply'] = False
                        else:
                            temp['status'] = 'available'

                        if bookmarked_jobs.get(job['job_id'], False) is False:
                            temp['card_details']['bookmarked'] = False
                            temp['card_details']['bookmark_id'] = None
                        else:
                            temp['card_details']['bookmarked'] = bookmarked_jobs[str(job['job_id'])]['bookmarked']
                            temp['card_details']['bookmark_id'] = bookmarked_jobs[str(job['job_id'])]['bookmark_id']

                        delta_days = today - temp['card_details']['posted_date']
                        temp['card_details']['posted_days'] = str(delta_days.days) + ' Days Ago'
                        apply_by_days = temp['card_details']['apply_by'] - today
                        temp['card_details']['days_left'] = apply_by_days.days
                        temp['card_details']['posted_date'] = datetime.strftime(temp['card_details']['posted_date'],
                                                                                '%d-%b-%Y')
                        temp['card_details']['apply_by'] = datetime.strftime(temp['card_details']['apply_by'],
                                                                             '%d-%b-%Y')

                        del temp['card_details']['job_id']
                        temp['smart_jobs_features'] = {}
                        if check_profile_completion['unlock_smart_jobs']:
                            preference_match_count = 0
                            preferences_match = {
                                'role_preferences': False,
                                'location_preferences': False,
                                'skill_preferences': False,
                                'account_preferences': False,
                                'manager_preferences': False,
                                'title_preferences': False
                            }
                            if job['role_id'] in role_list:
                                preferences_match['role_preferences'] = True
                                preference_match_count += 1
                            if job['location_id'] in location_list:
                                preferences_match['location_preferences'] = True
                                preference_match_count += 1
                            for prime_skill in job['primary_skills']:
                                if prime_skill in skills_pref_list:
                                    preferences_match['skill_preferences'] = True
                                    preference_match_count += 1
                            if job['account_id'] in account_list:
                                preferences_match['account_preferences'] = True
                                preference_match_count += 1
                            if job['resource_manager_id'] in manager_list:
                                preferences_match['manager_preferences'] = True
                                preference_match_count += 1
                            if job['job_title'] is not None:
                                if job['job_title'].lower() in titles_list:
                                    preferences_match['title_preferences'] = True
                                    preference_match_count += 1

                            # if "smart_job_preferences" is "Y" in request and out of 6 different preferences
                            # if even 1 of them is not true then that job should not be added in list.
                            if 'smart_job_preferences' in smart_job_filters_list and \
                                    preferences_match['role_preferences'] is False and \
                                    preferences_match['location_preferences'] is False and \
                                    preferences_match['skill_preferences'] is False and \
                                    preferences_match['account_preferences'] is False and \
                                    preferences_match['manager_preferences'] is False and \
                                    preferences_match['title_preferences'] is False:
                                continue

                            if job['primary_skills'] is None:
                                primary_skills = []
                            else:
                                primary_skills = [p_skill.lower() for p_skill in job['primary_skills']]
                            if job['secondary_skills'] is None:
                                secondary_skills = []
                            else:
                                secondary_skills = [s_skill.lower() for s_skill in job['secondary_skills']]
                            if job['additional_skills'] is None:
                                additional_skills = []
                            else:
                                additional_skills = [adt_skill.lower() for adt_skill in job['additional_skills']]
                            combined_job_skills = set(primary_skills + secondary_skills + additional_skills)
                            combined_skills_list = skills_list + list(combined_job_skills)
                            counter = Counter(combined_skills_list)
                            matched_count = 0
                            for key, value in counter.items():
                                if value > 1:
                                    matched_count += 1
                            temp['smart_jobs_features']['count_of_matching_skills'] = matched_count
                            if smart_job_filters_list.get('smart_job_skills', False):
                                if matched_count == 0:
                                    continue
                            if len(job_recommendations.values()) > 0 and len(smart_job_filters_list) != 0 :
                                temp['smart_jobs_features']['rank'] = job_recommendations[temp['job_id']]
                                job_skills = primary_skills + secondary_skills + additional_skills
                                job_skills = set(job_skills)
                                match_percent = (matched_count / len(job_skills)) * 100
                                temp['smart_jobs_features']['match_percent'] = match_percent
                                if job_recommendations[temp['job_id']] <= 20 and preference_match_count >= 2 \
                                        and match_percent >= 60:
                                    temp['smart_jobs_features']['match'] = 'Strong Match'
                                elif job_recommendations[temp['job_id']] <= 20 and \
                                        (preference_match_count > 0 and preference_match_count < 2) \
                                        and match_percent >= 60:
                                    temp['smart_jobs_features']['match'] = 'Good Match'
                                else:
                                    temp['smart_jobs_features']['match'] = None
                            else:
                                temp['smart_jobs_features']['rank'] = 0
                                temp['smart_jobs_features']['match_percent'] = 0
                                temp['smart_jobs_features']['match'] = None

                            temp['smart_jobs_features']['hot_job'] = temp['card_details']['hot_job']
                            if delta_days.days < 15:
                                temp['smart_jobs_features']['new_job'] = True
                            else:
                                temp['smart_jobs_features']['new_job'] = False
                            temp['smart_jobs_features']['preferences_match'] = preferences_match
                            temp['preferences_match_count'] = preference_match_count
                        try:

                            del temp['card_details']['hot_job']
                            del temp['card_details']['primary_skills']
                            del temp['card_details']['secondary_skills']
                            del temp['card_details']['additional_skills']
                            del temp['card_details']['grade_id']
                            del temp['card_details']['role_id']
                            del temp['card_details']['location_id']
                            del temp['card_details']['account_id']
                            del temp['card_details']['resource_manager_id']
                        except Exception as e:
                            pass
                        complete_job_results.append(temp)

                if filters.get('smart_job_sorting', False) is not False:
                    if filters['smart_job_sorting'] == 'preferences' and check_profile_completion['unlock_smart_jobs']:
                        complete_job_results.sort(key=lambda e: e['preferences_match_count'], reverse=True)
                    if filters['smart_job_sorting'] == 'relevance' and check_profile_completion['unlock_smart_jobs']:
                        complete_job_results.sort(key=lambda e: e['smart_jobs_features']['rank'])
                    if filters['smart_job_sorting'] == 'posted_date':
                        complete_job_results.sort(
                            key=lambda e: datetime.strptime(e['card_details']['posted_date'], '%d-%b-%Y'), reverse=True
                        )
                    if filters['smart_job_sorting'] == 'apply_date':
                        complete_job_results.sort(
                            key=lambda e: datetime.strptime(e['card_details']['apply_by'], '%d-%b-%Y'), reverse=True
                        )
                else:
                    if filters['smart_job_sorting'] == 'posted_date':
                        complete_job_results.sort(
                            key=lambda e: datetime.strptime(e['card_details']['posted_date'], '%d-%b-%Y'), reverse=True
                        )

                uow.session.close()
                if len(complete_job_results) > 0:
                    return {
                        'response': True,
                        'smart_jobs': check_profile_completion['unlock_smart_jobs'],
                        'total_results_count': len(complete_job_results),
                        'results': complete_job_results
                    }
                else:
                    return False
            else:
                return False
        else:
            return False


def get_applicable_titles_by_id(candidate_id: str, uow: PathfinderSQLUoW):
    with uow:
        results = uow.session.execute(
            "SELECT titles FROM applicable_titles WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ).first()
        uow.session.close()
        if results is not None:
            if len(results.titles) > 0:
                return results.titles
            else:
                return False
        else:
            return False


def get_applicable_domains_by_id(candidate_id: str, uow: PathfinderSQLUoW):
    with uow:
        results = uow.session.execute(
            "SELECT domains FROM applicable_domains WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ).first()
        if results is not None:
            return results.domains
        else:
            return False


def get_primary_id_using_unique_ident(table_name: str, column_name: str, unique_identifier: str,
                                       uow: PathfinderSQLUoW):
    """
    Get the id column using the unique identifier
    """
    primary_id = None
    with uow:
        if unique_identifier is not None and unique_identifier.strip() != "":
            primary_id = uow.session.execute(
                """SELECT id 
                FROM """ + table_name + """ WHERE """ + column_name + """= :unique_identifier""",
                dict(unique_identifier=unique_identifier)
            ).first()
    return primary_id


def pathfinder_parsing(resume: dict, tenant_id: str, minio_obj, ds_services: DSController, uow: PathfinderSQLUoW,  queue_conn: QueueUoW, elastic: ElasticUoW):
    with uow:
        extracted_skills = []
        additional_skills = []
        skill_categorization = []
        # Fetch candidate details
        extension_type = str(resume.get('extension_type')).replace('.', '')
        candidate_fetch = uow.session.execute(
            "SELECT CAST(id AS VARCHAR) as id, candidate_id, resume_url, resume_uploaded_name, resume_ext ,resume_size "
            "FROM candidate WHERE candidate_id = :candidate_id",
            dict(candidate_id=resume['candidate_id'])
        ).first()

        # Replace special characters from the file name since in postgres
        # insertion will not if special characters like apostrophe are present
        resume_file_name = os.path.splitext(resume['file_name'])[0]
        resume_file_name = re.sub('[^A-Za-z0-9]+', '', resume_file_name)

        # if extension type is not sent as part of payload compute it from the filename
        if not resume.get('extension_type'):
            extension_type = str(os.path.splitext(resume['file_name'])[1]).replace('.', '')

        # Pushing resume to blob storage and parsing
        if candidate_fetch is not None:
            if resume.get('resume_text') not in ["", None]:
                stored_resume = store_file(resume['resume_text'],
                                           resume_file_name + '_' + candidate_fetch.id,
                                           extension_type,
                                           minio_obj)

            elif candidate_fetch.resume_url is None and resume.get('resume_text') in ["", None]:
                with elastic:
                    try:
                        existing_candidate = elastic.elastic_repo.get_candidate_by_id(resume['candidate_id'])
                        analysis_payload = dict()
                        analysis_payload['TENANT-ID'] = tenant_id
                        analysis_payload['id'] = resume['candidate_id']
                        analysis_payload['client_id'] = tenant_id
                        analysis_payload['internal_role'] = existing_candidate['_source']['role']['role_name']
                        analysis_payload['grade'] = existing_candidate['_source']['grade_details']['grade_code']
                        analysis_payload['manually_created'] = False
                        analysis_payload['summary'] = ""
                        analysis_payload['experience'] = existing_candidate['_source']['total_exp']
                        analysis_payload['resume_text'] = resume['resume_text']
                        with queue_conn:
                            analysis_payload['TENANT-ID'] = tenant_id
                            queue_conn.queue_repo.publish_supply_analysis_task(analysis_payload)

                    except Exception as error:
                        rollbar.report_exc_info()


                return {'response': True, 'extracted_skills': extracted_skills,
                            'additional_skills': additional_skills,
                            'skill_categorization': skill_categorization,
                            'msg': 'candidate Ingested with out resume'
                        }

            else:
                #----------------- Logic to download the resume data from minio -------------
                resume_filename = candidate_fetch.resume_url
                blob_key = resume_filename.replace("-","")
                if candidate_fetch.resume_ext == "":
                    resume["extension_type"] = str(candidate_fetch.resume_uploaded_name).split('.')[-1]
                    extension_type = resume["extension_type"]
                else:
                    resume["extension_type"] = candidate_fetch.resume_ext
                if str(blob_key).endswith('.'):
                    blob_key = blob_key + resume["extension_type"]
                bucket_name = minio_obj.bucket
                stored_resume = download_resume_file(blob_key, candidate_fetch.id, bucket_name, minio_obj)
                if stored_resume:
                    resume["resume_text"] = stored_resume.get("resume_text")
                #resume["file_name"] = f'{candidate_fetch.resume_url.split("_")[0]}.{candidate_fetch.resume_ext}'
                resume["file_name"] = candidate_fetch.resume_uploaded_name
            if stored_resume is not False:
                parsed_response = ds_services.resume_parser(resume['resume_text'], tenant_id)
                if parsed_response['response']:
                    if parsed_response['parsed_resume'].get('resume_text', False) is not False:
                        skill_categorization_response = ds_services.profile_skill_categorization(
                            {'resume_parser_output': parsed_response['parsed_resume']}, tenant_id
                        )
                        if skill_categorization_response['response']:
                            skill_categorization = skill_categorization_response['predicted_skills']
                        skill_extraction_response = ds_services.profile_skill_extraction(
                            parsed_response['parsed_resume']['resume_text'], tenant_id
                        )
                        # rollbar.report_message('categorized_skills', extra_data=skill_categorization_response)
                        if skill_extraction_response['response']:
                            extracted_skills = skill_extraction_response['skills']
                        else:
                            return skill_extraction_response
                        if extracted_skills:
                            addl_skills = ds_services.fetch_inferred_skills(extracted_skills, tenant_id)
                            if addl_skills['response']:
                                additional_skills = addl_skills['skills']
                            else:
                                return addl_skills
                        uow.session.execute(
                            "UPDATE candidate SET resume_ext = '{resume_ext}', resume_url = '{resume_url}',"
                            " resume_size = '{resume_size}', resume_uploaded_name = '{resume_name}',"
                            " resume_uploaded_date = '{uploaded_date}', update_time = '{update_time}'"
                            " WHERE id = '{candidate_id}'".format(
                                resume_ext=extension_type,
                                resume_url=resume_file_name + '_' + candidate_fetch.id + '.' + extension_type,
                                resume_size=stored_resume['file_size'],
                                resume_name=resume_file_name,
                                uploaded_date=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                                update_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                                candidate_id=candidate_fetch.id
                            )
                        )
                        uow.commit()
                        for exp in parsed_response['parsed_resume']['meta_data']['company_project_info']['work']:
                            try:
                                exp_check = uow.session.execute(
                                    "SELECT count(*) as work_exp_count FROM work_experience WHERE company = :company AND "
                                    "start_date = :start_date AND end_date = :end_date AND candidate_id = :candidate_id",
                                    dict(
                                        company=str(exp['company']).strip(),
                                        start_date=datetime.strptime(exp['startDate'], "%Y-%m-%d").strftime('%Y-%m-%d'),
                                        end_date=datetime.strptime(exp['endDate'], "%Y-%m-%d").strftime('%Y-%m-%d'),
                                        candidate_id=resume['candidate_id']
                                    )
                                ).first()
                            except ValueError:
                                exp_check = uow.session.execute(
                                    "SELECT count(*) as work_exp_count FROM work_experience WHERE company = :company AND "
                                    "candidate_id = :candidate_id",
                                    dict(
                                        company=str(exp['company']).strip(),
                                        candidate_id=resume['candidate_id']
                                    )
                                ).first()

                            except TypeError:
                                exp_check = uow.session.execute(
                                    "SELECT count(*) as work_exp_count FROM work_experience WHERE company = :company AND "
                                    "candidate_id = :candidate_id",
                                    dict(
                                        company=str(exp['company']).strip(),
                                        candidate_id=resume['candidate_id']
                                    )
                                ).first()
                            if exp_check.work_exp_count == 0:
                                try:
                                    uow.session.execute(
                                        "INSERT INTO work_experience(id, candidate_id, company, start_date, end_date, title, employment_type)"
                                        " VALUES (:id, :candidate_id, :company, :start_date, :end_date, :title, :employment_type)",
                                        dict(
                                            id=uuid4(),
                                            candidate_id=resume['candidate_id'],
                                            company=str(exp['company']).strip(),
                                            start_date=datetime.strptime(exp['startDate'], "%Y-%m-%d").strftime(
                                                '%Y-%m-%d'),
                                            end_date=datetime.strptime(exp['endDate'], "%Y-%m-%d").strftime('%Y-%m-%d'),
                                            title=str(exp['position']),
                                            employment_type='Full-Time'
                                        )
                                    )
                                except ValueError:
                                    uow.session.execute(
                                        "INSERT INTO work_experience(id, candidate_id, company, start_date, end_date, title, employment_type)"
                                        " VALUES (:id, :candidate_id, :company, :start_date, :end_date, :title, :employment_type)",
                                        dict(
                                            id=uuid4(),
                                            candidate_id=resume['candidate_id'],
                                            company=str(exp['company']).strip(),
                                            start_date=None,
                                            end_date=None,
                                            title=str(exp['position']),
                                            employment_type='Full-Time'
                                        )
                                    )

                                except TypeError:
                                    uow.session.execute(
                                        "INSERT INTO work_experience(id, candidate_id, company, start_date, end_date, title, employment_type)"
                                        " VALUES (:id, :candidate_id, :company, :start_date, :end_date, :title, :employment_type)",
                                        dict(
                                            id=uuid4(),
                                            candidate_id=resume['candidate_id'],
                                            company=str(exp['company']).strip(),
                                            start_date=None,
                                            end_date=None,
                                            title=str(exp['position']),
                                            employment_type='Full-Time'
                                        )
                                    )
                                uow.commit()
                        for edu in parsed_response['parsed_resume']['meta_data']['education']:
                            try:
                                edu_check = uow.session.execute(
                                    "SELECT count(*) as edu_count FROM education WHERE candidate_id = :candidate_id AND"
                                    " institute = :institute AND start_date = :start_date AND end_date = :end_date"
                                    " AND course = :course",
                                    dict(
                                        candidate_id=resume['candidate_id'],
                                        institute=str(edu['institution']).strip(),
                                        start_date=datetime.strptime(edu['startDate'], "%Y-%m-%d").strftime('%Y-%m-%d'),
                                        end_date=datetime.strptime(edu['endDate'], "%Y-%m-%d").strftime('%Y-%m-%d'),
                                        course=str(edu['degree']).strip()
                                    )
                                ).first()

                            except ValueError:
                                edu_check = uow.session.execute(
                                    "SELECT count(*) as edu_count FROM education WHERE candidate_id = :candidate_id AND"
                                    " institute = :institute AND course = :course",
                                    dict(
                                        candidate_id=resume['candidate_id'],
                                        institute=str(edu['institution']).strip(),
                                        course=str(edu['degree']).strip()
                                    )
                                ).first()


                            except TypeError:
                                edu_check = uow.session.execute(
                                    "SELECT count(*) as edu_count FROM education WHERE candidate_id = :candidate_id AND"
                                    " institute = :institute AND course = :course",
                                    dict(
                                        candidate_id=resume['candidate_id'],
                                        institute=str(edu['institution']).strip(),
                                        course=str(edu['degree']).strip()
                                    )
                                ).first()
                            if edu_check.edu_count == 0:
                                try:
                                    uow.session.execute(
                                        "INSERT INTO education(id, candidate_id, institute, start_date, end_date, course)"
                                        " VALUES (:id, :candidate_id, :institute, :start_date, :end_date, :course)",
                                        dict(
                                            id=uuid4(),
                                            candidate_id=resume['candidate_id'],
                                            institute=str(edu['institution']).strip(),
                                            start_date=datetime.strptime(edu['startDate'], "%Y-%m-%d").strftime(
                                                '%Y-%m-%d'),
                                            end_date=datetime.strptime(edu['endDate'], "%Y-%m-%d").strftime('%Y-%m-%d'),
                                            course=str(edu['degree']).strip()
                                        )
                                    )
                                except ValueError:
                                    uow.session.execute(
                                        "INSERT INTO education(id, candidate_id, institute, start_date, end_date, course)"
                                        " VALUES (:id, :candidate_id, :institute, :start_date, :end_date, :course)",
                                        dict(
                                            id=uuid4(),
                                            candidate_id=resume['candidate_id'],
                                            institute=str(edu['institution']).strip(),
                                            start_date=None,
                                            end_date=None,
                                            course=str(edu['degree']).strip()
                                        )
                                    )
                                    uow.commit()

                                except TypeError:
                                    uow.session.execute(
                                        "INSERT INTO education(id, candidate_id, institute, start_date, end_date, course)"
                                        " VALUES (:id, :candidate_id, :institute, :start_date, :end_date, :course)",
                                        dict(
                                            id=uuid4(),
                                            candidate_id=resume['candidate_id'],
                                            institute=str(edu['institution']).strip(),
                                            start_date=None,
                                            end_date=None,
                                            course=str(edu['degree']).strip()
                                        )
                                    )
                                uow.commit()
                        for prj in parsed_response['parsed_resume']['meta_data']['company_project_info'][
                            'company_project_map']:
                            try:
                                prj_check = uow.session.execute(
                                    "SELECT count(*) as prj_count FROM project_candidate WHERE candidate_id = :candidate_id AND"
                                    " project_name = :project_name AND assignment_start_date = :start_date AND"
                                    " assignment_end_date = :end_date",
                                    dict(
                                        candidate_id=resume['candidate_id'],
                                        project_name=str(prj['company_name']).strip() + ' ' + str(
                                            prj['role_name']).strip(),
                                        start_date=datetime.strptime(
                                            str(prj['start_date']['year']) + '-' + str(
                                                prj['start_date']['month']) + '-01',
                                            "%Y-%m-%d"
                                        ).strftime('%Y-%m-%d'),
                                        end_date=datetime.strptime(
                                            str(prj['end_date']['year']) + '-' + str(prj['end_date']['month']) + '-01',
                                            "%Y-%m-%d"
                                        ).strftime('%Y-%m-%d')
                                    )
                                ).first()
                            except ValueError:
                                prj_check = uow.session.execute(
                                    "SELECT count(*) as prj_count FROM project_candidate WHERE candidate_id = :candidate_id AND"
                                    " project_name = :project_name AND assignment_start_date = :start_date AND"
                                    " assignment_end_date = :end_date",
                                    dict(
                                        candidate_id=resume['candidate_id'],
                                        project_name=str(prj['company_name']).strip() + ' ' + str(
                                            prj['role_name']).strip(),
                                        start_date=None,
                                        end_date=None
                                    )
                                ).first()

                            except TypeError:
                                prj_check = uow.session.execute(
                                    "SELECT count(*) as prj_count FROM project_candidate WHERE candidate_id = :candidate_id AND"
                                    " project_name = :project_name AND assignment_start_date = :start_date AND"
                                    " assignment_end_date = :end_date",
                                    dict(
                                        candidate_id=resume['candidate_id'],
                                        project_name=str(prj['company_name']).strip() + ' ' + str(
                                            prj['role_name']).strip(),
                                        start_date=None,
                                        end_date=None
                                    )
                                ).first()
                            if prj_check.prj_count == 0:
                                try:
                                    payload = ''
                                    if len(prj['company_sections']) != 0:
                                        for sentances in prj['company_sections'][0]['sentences']:
                                            payload += (' ' + sentances)
                                    project_extraction = ds_services.profile_skill_extraction(
                                        payload, tenant_id
                                    )
                                    if project_extraction['response']:
                                        proj_extracted_skills = project_extraction['skills']
                                    else:
                                        proj_extracted_skills = []
                                    try:
                                        uow.session.execute(
                                            "INSERT INTO project_candidate(id, candidate_id, project_name, project_id,"
                                            " assignment_start_date, assignment_end_date, is_current_employee, skills,"
                                            " responsibilities) VALUES (:id, :candidate_id, :project_name, :project_id,"
                                            " :start_date, :end_date, :current_emp, :skills, :responsibilities)",
                                            dict(
                                                id=uuid4(),
                                                candidate_id=resume['candidate_id'],
                                                project_name=str(prj['company_name']).strip() + ' ' + str(
                                                    prj['role_name']).strip(),
                                                project_id=resume['candidate_id'] + '-' + str(
                                                    prj['company_name']).strip(),
                                                start_date=datetime.strptime(
                                                    str(prj['start_date']['year']) + '-' + str(
                                                        prj['start_date']['month']) + '-01',
                                                    "%Y-%m-%d"
                                                ).strftime('%Y-%m-%d'),
                                                end_date=datetime.strptime(
                                                    str(prj['end_date']['year']) + '-' + str(
                                                        prj['end_date']['month']) + '-01',
                                                    "%Y-%m-%d"
                                                ).strftime('%Y-%m-%d'),
                                                current_emp=False,
                                                skills=proj_extracted_skills,
                                                responsibilities=payload
                                            )
                                        )
                                    except ValueError:
                                        uow.session.execute(
                                            "INSERT INTO project_candidate(id, candidate_id, project_name, project_id,"
                                            " assignment_start_date, assignment_end_date, is_current_employee, skills,"
                                            " responsibilities) VALUES (:id, :candidate_id, :project_name, :project_id,"
                                            " :start_date, :end_date, :current_emp, :skills, :responsibilities)",
                                            dict(
                                                id=uuid4(),
                                                candidate_id=resume['candidate_id'],
                                                project_name=str(prj['company_name']).strip() + ' ' + str(
                                                    prj['role_name']).strip(),
                                                project_id=resume['candidate_id'] + '-' + str(
                                                    prj['company_name']).strip(),
                                                start_date=None,
                                                end_date=None,
                                                current_emp=False,
                                                skills=proj_extracted_skills,
                                                responsibilities=payload
                                            )
                                        )

                                    except TypeError:
                                        uow.session.execute(
                                            "INSERT INTO project_candidate(id, candidate_id, project_name, project_id,"
                                            " assignment_start_date, assignment_end_date, is_current_employee, skills,"
                                            " responsibilities) VALUES (:id, :candidate_id, :project_name, :project_id,"
                                            " :start_date, :end_date, :current_emp, :skills, :responsibilities)",
                                            dict(
                                                id=uuid4(),
                                                candidate_id=resume['candidate_id'],
                                                project_name=str(prj['company_name']).strip() + ' ' + str(
                                                    prj['role_name']).strip(),
                                                project_id=resume['candidate_id'] + '-' + str(
                                                    prj['company_name']).strip(),
                                                start_date=None,
                                                end_date=None,
                                                current_emp=False,
                                                skills=proj_extracted_skills,
                                                responsibilities=payload
                                            )
                                        )
                                    uow.commit()
                                except KeyError:
                                    rollbar.report_exc_info()
                        with elastic:
                            try:
                                existing_candidate = elastic.elastic_repo.get_candidate_by_id(resume['candidate_id'])
                                analysis_payload = dict()
                                analysis_payload['TENANT-ID'] = tenant_id
                                analysis_payload['id'] = resume['candidate_id']
                                analysis_payload['client_id'] = tenant_id
                                analysis_payload['internal_role'] = existing_candidate['_source']['role']['role_name']
                                analysis_payload['grade'] = existing_candidate['_source']['grade_details']['grade_code']
                                analysis_payload['manually_created'] = False
                                analysis_payload['summary'] = ""
                                analysis_payload['experience'] = existing_candidate['_source']['total_exp']
                                analysis_payload['resume_text'] = resume['resume_text']
                                with queue_conn:
                                    analysis_payload['TENANT-ID'] = tenant_id
                                    queue_conn.queue_repo.publish_supply_analysis_task(analysis_payload)
                            except Exception as error:
                                rollbar.report_exc_info()

                        return {
                            'response': True,
                            'extracted_skills': extracted_skills,
                            'additional_skills': additional_skills,
                            'skill_categorization': skill_categorization,
                            'parser_response_time': parsed_response['parsed_resume'][
                                'total_response_time_from_ds_service'],
                            'skill_extraction_response_time': skill_extraction_response[
                                'total_response_time_from_ds_service']
                        }
                    else:
                        return {'response': False, 'message': 'Unable to Parse Resume'}
                else:
                    return parsed_response
            else:
                return {'response': False, 'message': 'Could not store the Resume'}
        else:
            return {'response': False, 'message': 'Candidate Not Found'}


def store_file(file: str, key: str, extension_type: str, minio_obj):
    decoded_file_text = b64decode(file)
    # Store file in MinIO
    try:
        filename = key.replace('-', '') + '.' + extension_type.replace('.', '')
        result = minio_obj.store(None, filename, decoded_file_text)
        return_result = {
            'file_size': result['file_size'],
            'decoded_file_text': decoded_file_text
        }
        return return_result
    except Exception as e:
        rollbar.report_exc_info()
        return False


def download_resume_file(file: str, key: str, bucket_name: str, minio_obj):
    try:
        filename = file
        result = minio_obj.fetch(bucket_name, filename, 30)
        resume_url = result.get("data")
        r = requests.get(resume_url)
        resume_data = ""
        if r.status_code == 200:
            resume_data = r.content
        resume_text = b64encode(resume_data).decode()
        tmp = f'{os.getcwd()}/tempfile'
        with open(tmp,'wb') as fl:
            fl.write(resume_data)

        file_stat = os.stat(tmp)
        file_size = file_stat.st_size
        try:
            os.remove(tmp)
        except:
            pass
        return_result = {
            'file_size': file_size,
            'resume_text': resume_text
        }
        return return_result
    except Exception as e:
        rollbar.report_exc_info()
        return False

def picture_storage(picture: dict, minio_obj, uow: PathfinderSQLUoW):
    with uow:
        candidate_fetch = uow.session.execute(
            "SELECT CAST(id AS VARCHAR) as id FROM candidate WHERE"
            " candidate_id = :candidate_id",
            dict(candidate_id=picture['candidate_id'])
        ).first()
        key = str(candidate_fetch.id).replace('-', '') + '_pic'
        try:
            result = store_file(picture['picture'], key, picture['extension_type'].replace('.', ''), minio_obj)
        except:
            return {'response': False, 'message': 'Could not store picture'}
        uow.session.execute(
            "UPDATE candidate SET picture_url = '{}', update_time = '{}' WHERE candidate_id = '{}'".format(
                key + '.' + picture['extension_type'].replace('.', ''),
                datetime.now(pytz.timezone('Asia/Kolkata')).strftime('%Y-%m-%d %H:%M:%S'),
                picture['candidate_id']
            )
        )
        uow.commit()
        if result is False:
            return {'response': False, 'message': 'Could not store picture'}
        return {'response': True}


def certificate_storage(certificate: dict, minio_obj, uow: PathfinderSQLUoW):
    with uow:
        if certificate['id'] is not None:
            certificate_fetch = uow.session.execute(
                "SELECT CAST(id AS VARCHAR) AS id FROM certificate WHERE"
                " id = :id",
                dict(id=certificate['id'])
            ).first()
            certificate_id = None
            if certificate_fetch is not None:
                certificate_id = str(certificate_fetch.id)
                key = str(certificate_fetch.id).replace('-', '') + '_cert'
                try:
                    result = store_file(
                        certificate['certificate'], key, certificate['extension_type'].replace('.', ''),
                        minio_obj
                    )
                except:
                    return {'response': False, 'message': 'Could not certificate picture'}
                uow.session.execute(
                    "UPDATE certificate SET image_url = '{image_url}' WHERE candidate_id = '{candidate_id}'".format(
                        image_url=key + '.' + certificate['extension_type'].replace('.', ''),
                        candidate_id=certificate['candidate_id']
                    )
                )
            else:
                certificate_id = str(uuid4())
                key = str(certificate_id).replace('-', '') + '_cert'
                try:
                    result = store_file(
                        certificate['certificate'], key, certificate['extension_type'].replace('.', ''),
                        minio_obj
                    )
                except:
                    return {'response': False, 'message': 'Could not certificate picture'}
        else:
            certificate_id = str(uuid4())
            key = str(certificate_id).replace('-', '') + '_cert'
            try:
                result = store_file(
                    certificate['certificate'], key, certificate['extension_type'].replace('.', ''),
                    minio_obj
                )
            except:
                return {'response': False, 'message': 'Could not certificate picture'}
        if result is False:
            return {'response': False, 'message': 'Could not upload certificate picture'}
        return {
            'response': True,
            'certificate_id': certificate_id,
            'extension_type': certificate['extension_type'].replace('.', ''),
            'file_name': certificate['file_name']
        }


def get_total_jobs_and_candidate(uow: PathfinderSQLUoW):
    """
    It will fetch total jobs and total candidate from project_jobs and project_candidate.

    Parameters:
        uow (PathfinderSQLUoW): Pathfinder sql uow.
    Returns:
        total_jobs, total_candidates
    Raises:
        None
    """
    _jobs_count = uow.session.execute("SELECT count(*) AS job_count FROM project_job").first()
    _candidate_count = uow.session.execute("SELECT count(*) AS candidate_count FROM project_candidate").first()

    total_jobs = _jobs_count.job_count if _jobs_count is not None else 0
    total_candidates = _candidate_count.candidate_count if _candidate_count is not None else 0
    return total_jobs, total_candidates


def get_specialization_hash(complete_skills_list: List[str]):
    """
    It will generate hash code for specialization.

    Parameters:
        complete_skills_list (List[str]): List of skills.
    Returns:
        hashcode
    Raises:
        None
    """
    combined_skills_string = '-'.join(complete_skills_list)
    hash_obj = hashlib.md5(combined_skills_string.encode())
    specialization_hash = hash_obj.hexdigest()
    return specialization_hash


def fetch_project_skills_by_candidate(candidate_id: str, uow: PathfinderSQLUoW):
    project_skills = []
    with uow:
        project_skills_list = list(uow.session.execute(
            "SELECT skills FROM project_candidate WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        if len(project_skills_list) > 0:
            for project_skill in project_skills_list:
                if project_skill.skills is not None:
                    for skill in project_skill.skills:
                        project_skills.append({
                            'skill_name': skill,
                            'skill_proficiency': 1
                        })
            return {'response': True, 'project_skills': project_skills}
        else:
            return {'response': False, 'message': 'No Projects found on profile'}

def get_interested_specialization(candidate_id: str, uow: PathfinderSQLUoW):
    interest_specializations_dict = {}
    with uow:
        interested_specialization = list(uow.session.execute(
            """SELECT s.specialization_name as name, CAST(s.id AS VARCHAR) AS specialization_id, ss.skill_name,
            ss.skill_type FROM specialization s INNER JOIN specialization_skills ss ON s.id=ss.specialization_id
            WHERE candidate_id = :candidate_id AND active = TRUE""",
            dict(candidate_id=candidate_id)
        ))

        for specialization in interested_specialization:
            if interest_specializations_dict.get(specialization['specialization_id'], False) is False:
                interest_specializations_dict[specialization['specialization_id']] = {'mandatory': [], 'additional': []}
                if specialization['skill_type'] == 'primary':
                    interest_specializations_dict[specialization['specialization_id']]['mandatory'].append(
                        specialization['skill_name'].lower()
                    )
                if specialization['skill_type'] == 'secondary':
                    interest_specializations_dict[specialization['specialization_id']]['additional'].append(
                        specialization['skill_name'].lower()
                    )
            else:
                if specialization['skill_type'] == 'primary':
                    interest_specializations_dict[specialization['specialization_id']]['mandatory'].append(
                        specialization['skill_name'].lower()
                    )
                if specialization['skill_type'] == 'secondary':
                    interest_specializations_dict[specialization['specialization_id']]['additional'].append(
                        specialization['skill_name'].lower()
                    )
        return interest_specializations_dict

def prepare_data_for_specialization_recommendation(candidate_id: str, ds_services: DSController, uow: PathfinderSQLUoW):
    with uow:
        titles = []
        role = ''

        _skills_list_len, primary_skills, secondary_skills = get_primary_secondary_skills(
            candidate_id, uow, ds_services
        )
        if _skills_list_len == 0:
            return False, {'response': False, 'message': 'No skills found on profile'}

        if len(primary_skills) == 0 or len(secondary_skills) == 0:
            return False, {'response': False, 'message': 'Too few skills found on profile'}

        project_skill_result = fetch_project_skills_by_candidate(candidate_id, uow)
        if project_skill_result['response']:
            project_skills = project_skill_result['project_skills']
        else:
            return False, {'response': False, 'message': 'No Projects found on profile'}

        titles_list = get_applicable_titles_by_id(candidate_id, uow)
        if titles_list:
            titles = titles_list

        fetch_role = EntityService.get_role_by_candidate_id(candidate_id, uow)
        if fetch_role is not None:
            role = fetch_role.role
            titles.append(fetch_role.title)

        interest_specializations_dict = get_interested_specialization(candidate_id, uow)

        _specialization_feedback = list(uow.session.execute("""
            SELECT DISTINCT ON (specialization_hash) specialization_hash, liked, rank 
            FROM specialization_feedback WHERE candidate_id = :candidate_id 
            """, dict(candidate_id=candidate_id)))
        specialization_feedback = {s.specialization_hash: {'liked': s.liked, 'rank': s.rank}
                                   for s in _specialization_feedback}

        return True, {
            'primary_skills': primary_skills,
            'secondary_skills': secondary_skills,
            'project_skills': project_skills,
            'titles': titles,
            'role': role,
            'interest_specializations_dict': interest_specializations_dict,
            'specialization_feedback': specialization_feedback
        }

def fetch_specialization_recommendations(candidate_id: str, tenant_id: str, ds_services: DSController, uow: PathfinderSQLUoW) -> dict:
    with uow:

        response, result = prepare_data_for_specialization_recommendation(candidate_id, ds_services, uow)
        if not response:
            return result

        #@ [ PF-2270 ]
        primary_skills, secondary_skills, project_skills, titles, role, interest_specializations_dict, \
        specialization_feedback = itemgetter('primary_skills', 'secondary_skills', 'project_skills',
                                                 'titles', 'role', 'interest_specializations_dict',
                                                 'specialization_feedback')(result)

        total_jobs, total_candidates = get_total_jobs_and_candidate(uow)
        recommendations = ds_services.fetch_specialization_recommendations_for_profile({
            'primary_skills': primary_skills,
            'secondary_skills': secondary_skills,
            'project_skills': [],
            'titles': titles,
            'role': role
        }, tenant_id)

        if recommendations['response']:
            specializations = {}
            all_skills = {}
            # Get list of all  interested/created specializations skills set
            # pattern:== ":mand:python<->java:addl:sql<->html"
            interest_specializations_skills_set_dict = dict()
            for key, value in interest_specializations_dict.items():
                interest_specializations_skills_set = ""
                interest_specializations_mand_skills_set = \
                    "<->".join(sorted(each_mandatory_skill.lower() for
                                      each_mandatory_skill in value['mandatory']))
                interest_specializations_addl_skills_set = \
                    "<->".join(sorted(each_mandatory_skill.lower() for
                                      each_mandatory_skill in value['additional']))
                if interest_specializations_mand_skills_set:
                    interest_specializations_skills_set += ":mand:" + interest_specializations_mand_skills_set
                if interest_specializations_addl_skills_set:
                    interest_specializations_skills_set += ":addl:" + interest_specializations_addl_skills_set
                if interest_specializations_skills_set not in interest_specializations_skills_set_dict.keys():
                    interest_specializations_skills_set_dict[interest_specializations_skills_set] = key

            if recommendations['recommendations'].get('Skill Specialisation', False) is not False:
                for index, specialization in enumerate(recommendations['recommendations']['Skill Specialisation']):
                    specialization_skills_set = ""
                    complete_skills_list = []
                    temp_spec = {
                        'mandatory_skills': [],
                        'additional_skills': [],
                        'mandatory': True,
                        'interested': False,
                        'feedback': {
                            'action_performed': False,
                            'liked': False
                        }
                    }
                    spec_skills_list = []

                    for idx, spec_list in enumerate((specialization['Mandatory Skills'],specialization['Additional Skills'])):
                        for spec in spec_list:
                            temp = dict()
                            temp['skill_name'], temp['trending'], temp['skill_match'] = spec[0], spec[1], spec[2]
                            if idx == 0:
                                temp_spec['mandatory_skills'].append(temp)
                            else:
                                temp_spec['additional_skills'].append(temp)
                            spec_skills_list.append("'" + spec[0] + "'")
                            complete_skills_list.append(spec[0].lower())

                    specialization_mandatory_skills_set = "<->".join(sorted(each[0].lower()
                                                                    for each in specialization['Mandatory Skills']))
                    specialization_additional_skills_set = "<->".join(sorted(each[0].lower()
                                                                    for each in specialization['Additional Skills']))
                    if specialization_mandatory_skills_set:
                        specialization_skills_set += ":mand:"+specialization_mandatory_skills_set
                    if specialization_additional_skills_set:
                        specialization_skills_set += ":addl:"+specialization_additional_skills_set

                    if specialization_skills_set in interest_specializations_skills_set_dict.keys():
                        temp_spec['interested'] = True
                        temp_spec['specialization_id'] = interest_specializations_skills_set_dict[
                            specialization_skills_set]

                    temp_spec['mandatory'] = True if specialization['Specialisation Flag'] else False
                    temp_spec['name'] = 'Specialisation ' + str(index + 1)
                    specialization_hash = get_specialization_hash(complete_skills_list)

                    # If no feedback is available then we proceed or if feedback is available then we
                    # verify if feedback was positive, if yes then we make action_performed = True.
                    if specialization_feedback.get(specialization_hash, False) is not False:
                        if specialization_feedback[specialization_hash]['liked']:
                            temp_spec['feedback']['action_performed'] = True
                            temp_spec['feedback']['liked'] = specialization_feedback[specialization_hash]['liked']
                            temp_spec['specialization_id'] = str(uuid4())
                            all_skills[temp_spec['specialization_id']] = spec_skills_list
                            specializations[temp_spec['specialization_id']] = temp_spec
                        else: # disliked
                            continue
                    else:
                        temp_spec['specialization_id'] = str(uuid4())
                        all_skills[temp_spec['specialization_id']] = spec_skills_list
                        specializations[temp_spec['specialization_id']] = temp_spec

                for specialization_id, skills in all_skills.items():
                    matched_jobs = 0
                    matched_candidates = 0
                    for skill in skills:
                        fetch_jobs_matching_skills = uow.session.execute(
                            "SELECT count(*) AS matched_jobs_count FROM project_job WHERE"
                            " {skill} = ANY(skills)".format(skill=skill)
                        ).first()
                        matched_jobs += fetch_jobs_matching_skills.matched_jobs_count
                        fetch_candidates_matching_skills = uow.session.execute(
                            "SELECT count(*) AS matched_candidates FROM project_candidate WHERE"
                            " {skill} = ANY(skills)".format(skill=skill)
                        ).first()
                        matched_candidates += fetch_candidates_matching_skills.matched_candidates
                    try:
                        opportunity_percent = (math.floor(matched_jobs / total_jobs)) * 100
                    except ZeroDivisionError:
                        opportunity_percent = 0
                    specializations[specialization_id]['opportunities_percent'] = opportunity_percent
                    try:
                        candidates_percent = math.floor((matched_candidates / total_candidates) * 100)
                    except ZeroDivisionError:
                        candidates_percent = 0
                    specializations[specialization_id]['candidates_percent'] = candidates_percent

                return {
                    'response': True,
                    'total_recommendations': len(specializations),
                    'results': specializations
                }
            return recommendations['recommendations']
        else:
            return recommendations

def fetch_profile_specializations(candidate_id: str, tenant_id: str, ds_services: DSController, uow: PathfinderSQLUoW):

    response, result = prepare_data_for_specialization_recommendation(candidate_id, ds_services, uow)
    if not response:
        return result

    primary_skills = result['primary_skills']
    secondary_skills = result['secondary_skills']
    project_skills = result['project_skills']
    titles = result['titles']
    role = result['role']

    recommendations = ds_services.fetch_profile_specializations({
        'primary_skills': primary_skills,
        'secondary_skills': secondary_skills,
        'project_skills': project_skills,
        'titles': titles,
        'role': role
    }, tenant_id)

    if recommendations['response']:
        if recommendations['recommendations'].get('Skill Specialisation', False) is not False:
            specializations = []
            for specialization in recommendations['recommendations']['Skill Specialisation']:
                temp_spec = dict()
                temp_spec['mandatory_skills'] = []
                temp_spec['additional_skills'] = []
                temp_spec['mandatory'] = True
                for spec in specialization['Mandatory Skills']:
                    temp = dict()
                    temp['skill_name'] = spec[0]
                    temp['trending'] = spec[1]
                    temp['skill_match'] = spec[2]
                    temp_spec['mandatory_skills'].append(temp)
                for spec in specialization['Additional Skills']:
                    temp = dict()
                    temp['skill_name'] = spec[0]
                    temp['trending'] = spec[1]
                    temp['skill_match'] = spec[2]
                    temp_spec['additional_skills'].append(temp)
                temp_spec['mandatory'] = True if specialization['Specialisation Flag'] else False
                specializations.append(temp_spec)
            return {
                'response': True,
                'current_role': role,
                'results': specializations
            }
        else:
            return recommendations['recommendations']
    else:
        return recommendations


def fetch_role_specialization(candidate_id: str, role_name: str, tenant_id: str,
                              ds_services: DSController, uow: PathfinderSQLUoW):
    response, result = prepare_data_for_specialization_recommendation(candidate_id, ds_services, uow)
    if not response:
        return result

    primary_skills = result['primary_skills']
    secondary_skills = result['secondary_skills']
    project_skills = result['project_skills']
    titles = result['titles']
    role = result['role']
    interest_specializations_dict = result['interest_specializations_dict']
    specialization_feedback = result['specialization_feedback']

    recommendations = ds_services.fetch_role_specializations({
        'primary_skills': primary_skills,
        'secondary_skills': secondary_skills,
        'project_skills': project_skills,
        'titles': titles,
        'role': role,
        'next_role': role_name
    }, tenant_id)

    if recommendations['response']:
        specializations = []
        if recommendations['recommendations'].get('Skill Specialisation', False) is not False:
            for index, specialization in enumerate(recommendations['recommendations']['Skill Specialisation']):
                complete_skills_list = []
                temp_spec = {
                    'mandatory_skills': [],
                    'additional_skills': [],
                    'mandatory': True,
                    'interested': False,
                    'feedback': {
                        'action_performed': False,
                        'liked': False
                    }
                }
                mandatory_match = {}
                additional_match = {}

                for spec in specialization['Mandatory Skills']:
                    temp = dict()
                    temp['skill_name'] = spec[0]
                    temp['trending'] = spec[1]
                    temp['skill_match'] = spec[2]
                    temp_spec['mandatory_skills'].append(temp)
                    complete_skills_list.append(spec[0].lower())
                    for key, value in interest_specializations_dict.items():
                        if spec[0].lower() in value['mandatory']:
                            if mandatory_match.get(key, False) is not False:
                                mandatory_match[key] += 1
                            else:
                                mandatory_match[key] = 1

                for spec in specialization['Additional Skills']:
                    temp = dict()
                    temp['skill_name'] = spec[0]
                    temp['trending'] = spec[1]
                    temp['skill_match'] = spec[2]
                    temp_spec['additional_skills'].append(temp)
                    complete_skills_list.append(spec[0].lower())
                    for key, value in interest_specializations_dict.items():
                        if spec[0].lower() in value['additional']:
                            if additional_match.get(key, False) is not False:
                                additional_match[key] += 1
                            else:
                                additional_match[key] = 1

                mandatory_skills_count = len(temp_spec['mandatory_skills'])
                additional_skills_count = len(temp_spec['additional_skills'])
                for mand_key, mand_value in mandatory_match.items():
                    for addl_key, addl_value in additional_match.items():
                        if mand_key == addl_key:
                            if mand_value == mandatory_skills_count and addl_value == additional_skills_count:
                                temp_spec['interested'] = True
                                temp_spec['specialization_id'] = mand_key

                specialization_hash = get_specialization_hash(complete_skills_list)
                # If no feedback is available then we proceed or if feedback is available then we
                # verify if feedback was positive, if yes then we make action_performed = True.
                # if feedback was false, then we remove that specialization.
                if specialization_feedback.get(specialization_hash, False) is not False:
                    if specialization_feedback[specialization_hash]['liked']:
                        temp_spec['feedback']['action_performed'] = True
                        temp_spec['feedback']['liked'] = specialization_feedback[specialization_hash]['liked']
                    else:
                        continue

                temp_spec['mandatory'] = True if specialization['Specialisation Flag'] else False
                temp_spec['courses_count'] = 3
                temp_spec['name'] = 'Specialization ' + str(index + 1)
                temp_spec['specialization_id'] = str(uuid4())
                specializations.append(temp_spec)
            return {
                'response': True,
                'results': specializations
            }
        else:
            return {'response': False, 'message': 'Invalid response from DS Service'}
    else:
        return recommendations


def specialization_feedback_exists(payload: dict, uow: PathfinderSQLUoW) -> bool:
    """
    Verify if specialization feedback exists for requested candidate_id and specialization_id.

    Parameters:
        payload (dict): This is a request object.
        uow (PathfinderSQLUoW): Pathfinder sql uow.
    Returns:
        True if specialization feedback exists else False.
    Raises:
        None
    """
    with uow:
        specialization_feedback = list(uow.session.execute(
            """SELECT liked FROM specialization_feedback 
            WHERE specialization_id = :specialization_id AND 
            candidate_id = :candidate_id""",
            dict(specialization_id=payload['specialization_id'],
                 candidate_id=payload['candidate_id'])
        ))
        return True if len(specialization_feedback) > 0 else False

def fetch_selected_specialization_by_id(
        spec_id: str, candidate_id: str, ds_services: DSController, uow: PathfinderSQLUoW
):
    with uow:
        interested_specialization = list(uow.session.execute(
            "SELECT s.specialization_name as name, CAST(s.id AS VARCHAR) AS specialization_id, ss.skill_name,"
            " ss.skill_type FROM specialization s INNER JOIN specialization_skills ss ON s.id=ss.specialization_id"
            " WHERE s.id = :spec_id AND active = TRUE",
            dict(spec_id=spec_id)
        ))
        if interested_specialization is None:
            return {'response': False, 'message': 'Unable to Fetch Specialization'}
        skills_list = []
        fetch_candidate_skills = list(uow.session.execute(
            "SELECT name FROM skill WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        if len(fetch_candidate_skills) > 0:
            for skill in fetch_candidate_skills:
                skills_list.append(skill.name)
        specializations = {}
        all_skills = {}
        for specialization in interested_specialization:
            if specializations.get(specialization.specialization_id, False) is False:
                specializations[specialization.specialization_id] = {
                    'mandatory_skills': [],
                    'additional_skills': [],
                    'name': specialization.name,
                    'specialization_id': specialization.specialization_id,
                    'courses_count': 3
                }
            skill_trend = False
            skill_trend_response = fetch_skills_trends_for_skill(specialization.skill_name, ds_services)
            if skill_trend_response['response']:
                if len(skill_trend_response['trends']) > 0:
                    skill_trend = skill_trend_response['trends'][0]['trending']
            if specialization.skill_type == 'primary':
                skill_match = False
                if specialization.skill_name in skills_list:
                    skill_match = True
                specializations[specialization.specialization_id]['mandatory_skills'].append(
                    {
                        'skill_name': specialization.skill_name,
                        'trending': skill_trend,
                        'skill_match': skill_match
                    }
                )
            if specialization.skill_type == 'secondary':
                skill_match = False
                if specialization.skill_name in skills_list:
                    skill_match = True
                specializations[specialization.specialization_id]['additional_skills'].append(
                    {
                        'skill_name': specialization.skill_name,
                        'trending': skill_trend,
                        'skill_match': skill_match
                    }
                )
            if all_skills.get(specialization.specialization_id, False) is False:
                all_skills[specialization.specialization_id] = []
            all_skills[specialization.specialization_id].append(specialization.skill_name)

        matched_jobs = 0
        matched_candidates = 0
        total_jobs, total_candidates = get_total_jobs_and_candidate(uow)
        for specialization_id, skills in all_skills.items():
            for skill in skills:
                fetch_jobs_matching_skills = uow.session.execute(
                    "SELECT count(*) AS matched_jobs_count FROM project_job WHERE"
                    " '{skill}' = ANY(skills)".format(skill=skill)
                ).first()
                matched_jobs += fetch_jobs_matching_skills.matched_jobs_count
                fetch_candidates_matching_skills = uow.session.execute(
                    "SELECT count(*) AS matched_candidates FROM project_candidate WHERE"
                    " '{skill}' = ANY(skills)".format(skill=skill)
                ).first()
                matched_candidates += fetch_candidates_matching_skills.matched_candidates
            try:
                opportunity_percent = (math.floor(matched_jobs / total_jobs)) * 100
            except ZeroDivisionError:
                opportunity_percent = 0
            specializations[specialization_id]['opportunities_percent'] = opportunity_percent
            try:
                candidates_percent = math.floor((matched_candidates / total_candidates) * 100)
            except ZeroDivisionError:
                candidates_percent = 0
            specializations[specialization_id]['candidates_percent'] = candidates_percent
        return {
            'response': True,
            'result': specializations
        }


def check_specialization(search_parameter: str, candidate_id: str, uow: PathfinderSQLUoW):
    with uow:
        check_specialization = uow.session.execute(
            "SELECT count(*) as spec_count FROM specialization WHERE "
            "specialization_name = :search_parameter AND"
            " candidate_id = :candidate_id AND active = TRUE",
            dict(search_parameter=search_parameter, candidate_id=candidate_id)
        ).first()
        if check_specialization is not None:
            if check_specialization.spec_count > 0:
                return False
            else:
                return True
        else:
            return True


def fetch_selected_specialization_by_name(
        spec_name: str, candidate_id: str, ds_services: DSController, uow: PathfinderSQLUoW
):
    with uow:
        interested_specialization = list(uow.session.execute(
            """SELECT s.specialization_name as name, CAST(s.id AS VARCHAR) AS specialization_id, ss.skill_name,
            ss.skill_type FROM specialization s INNER JOIN specialization_skills ss ON s.id=ss.specialization_id
            WHERE s.specialization_name = :spec_name AND s.candidate_id = :candidate_id AND active = TRUE""",
            dict(spec_name=spec_name, candidate_id=candidate_id)
        ))
        if interested_specialization is None:
            return {'response': False, 'message': 'Unable to Fetch Specialization'}
        skills_list = []
        fetch_candidate_skills = list(uow.session.execute(
            "SELECT name FROM skill WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        if len(fetch_candidate_skills) > 0:
            for skill in fetch_candidate_skills:
                skills_list.append(skill.name.lower())
        specializations = {}
        all_skills = {}
        for specialization in interested_specialization:
            if specializations.get(specialization.specialization_id, False) is False:
                specializations[specialization.specialization_id] = {
                    'mandatory_skills': [],
                    'additional_skills': [],
                    'name': specialization.name,
                    'specialization_id': specialization.specialization_id,
                    'courses_count': 3
                }
            skill_trend = False
            skill_trend_response = fetch_skills_trends_for_skill(specialization.skill_name, ds_services)
            if skill_trend_response['response']:
                if len(skill_trend_response['trends']) > 0:
                    skill_trend = skill_trend_response['trends'][0]['trending']
            if specialization.skill_type == 'primary':
                skill_match = False
                if specialization.skill_name.lower() in skills_list:
                    skill_match = True
                specializations[specialization.specialization_id]['mandatory_skills'].append(
                    {
                        'skill_name': specialization.skill_name,
                        'trending': skill_trend,
                        'skill_match': skill_match
                    }
                )
            if specialization.skill_type == 'secondary':
                skill_match = False
                if specialization.skill_name.lower() in skills_list:
                    skill_match = True
                specializations[specialization.specialization_id]['additional_skills'].append(
                    {
                        'skill_name': specialization.skill_name,
                        'trending': skill_trend,
                        'skill_match': skill_match
                    }
                )
            if all_skills.get(specialization.specialization_id, False) is False:
                all_skills[specialization.specialization_id] = []
            all_skills[specialization.specialization_id].append(specialization.skill_name)

        matched_jobs = 0
        matched_candidates = 0

        total_jobs, total_candidates = get_total_jobs_and_candidate(uow)
        for specialization_id, skills in all_skills.items():
            for skill in skills:
                fetch_jobs_matching_skills = uow.session.execute(
                    "SELECT count(*) AS matched_jobs_count FROM project_job WHERE"
                    " '{skill}' = ANY(skills)".format(skill=skill)
                ).first()
                matched_jobs += fetch_jobs_matching_skills.matched_jobs_count
                fetch_candidates_matching_skills = uow.session.execute(
                    "SELECT count(*) AS matched_candidates FROM project_candidate WHERE"
                    " '{skill}' = ANY(skills)".format(skill=skill)
                ).first()
                matched_candidates += fetch_candidates_matching_skills.matched_candidates
            try:
                opportunity_percent = (math.floor(matched_jobs / total_jobs)) * 100
            except ZeroDivisionError:
                opportunity_percent = 0
            specializations[specialization_id]['opportunities_percent'] = opportunity_percent
            try:
                candidates_percent = math.floor((matched_candidates / total_candidates) * 100)
            except ZeroDivisionError:
                candidates_percent = 0
            specializations[specialization_id]['candidates_percent'] = candidates_percent
        return {
            'response': True,
            'result': specializations
        }


def fetch_interested_specializations(candidate_id: str, ds_services: DSController, uow: PathfinderSQLUoW):
    with uow:
        _interested_specialization = list(uow.session.execute(
            """
            SELECT s.specialization_name as name, CAST(s.id AS VARCHAR) AS specialization_id, 
            ss.skill_name, s.update_time, ss.skill_type 
            FROM specialization s INNER JOIN specialization_skills ss ON s.id=ss.specialization_id 
            WHERE candidate_id = :candidate_id AND active = TRUE ORDER BY s.update_time DESC
            """, dict(candidate_id=candidate_id)
        ))
        _fetch_candidate_skills = list(uow.session.execute(
            "SELECT name FROM skill WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))

        _interested_spec_skills = [spec.skill_name for spec in _interested_specialization]
        skills_list = [str(skill.name).strip().lower() for skill in _fetch_candidate_skills]

        total_jobs, total_candidates = get_total_jobs_and_candidate(uow)
        skills_trend = fetch_skill_trends(_interested_spec_skills, ds_services)

        specializations = {}
        all_skills = {}
        for specialization in _interested_specialization:
            skill_name = str(specialization.skill_name).strip()

            if specializations.get(specialization.specialization_id, False) is False:
                specializations[specialization.specialization_id] = {
                    'mandatory_skills': [],
                    'additional_skills': [],
                    'name': specialization.name,
                    'specialization_id': specialization.specialization_id
                }

            if specialization.skill_type == 'primary':
                skill_match_flag = False
                if skill_name.lower() in skills_list or skill_name.lower() in _interested_spec_skills:
                    skill_match_flag = True
                specializations[specialization.specialization_id]['mandatory_skills'].append({
                    'skill_name': specialization.skill_name,
                    'trending': True if skill_name in skills_trend and skills_trend[skill_name] else False,
                    'skill_match': skill_match_flag
                })

            if specialization.skill_type == 'secondary':
                skill_match_flag = False
                if skill_name.lower() in skills_list or skill_name.lower() in _interested_spec_skills:
                    skill_match_flag = True
                specializations[specialization.specialization_id]['additional_skills'].append({
                    'skill_name': specialization.skill_name,
                    'trending': True if skill_name in skills_trend and skills_trend[skill_name] else False,
                    'skill_match': skill_match_flag
                })

            if all_skills.get(specialization.specialization_id, False) is False:
                all_skills[specialization.specialization_id] = []
            all_skills[specialization.specialization_id].append(specialization.skill_name)

        matched_jobs = 0
        matched_candidates = 0

        for specialization_id, skills in all_skills.items():
            for skill in skills:
                fetch_jobs_matching_skills = uow.session.execute(
                    "SELECT count(*) AS matched_jobs_count FROM project_job WHERE"
                    " '{skill}' = ANY(skills)".format(skill=skill)
                ).first()
                matched_jobs += fetch_jobs_matching_skills.matched_jobs_count
                fetch_candidates_matching_skills = uow.session.execute(
                    "SELECT count(*) AS matched_candidates FROM project_candidate WHERE"
                    " '{skill}' = ANY(skills)".format(skill=skill)
                ).first()
                matched_candidates += fetch_candidates_matching_skills.matched_candidates
            try:
                opportunity_percent = (math.floor(matched_jobs / total_jobs)) * 100
            except ZeroDivisionError:
                opportunity_percent = 0
            specializations[specialization_id]['opportunities_percent'] = opportunity_percent
            try:
                candidates_percent = math.floor((matched_candidates / total_candidates) * 100)
            except ZeroDivisionError:
                candidates_percent = 0
            specializations[specialization_id]['candidates_percent'] = candidates_percent
        return {
            'response': True,
            'total_interested_count': len(specializations),
            'results': specializations
        }


def skill_feedback_exists(payload: dict, uow: PathfinderSQLUoW):
    """
    Verify if skill feedback exists for requested candidate_id and skill_name.

    Parameters:
        payload (dict): This is a request object.
        uow (PathfinderSQLUoW): Pathfinder sql uow.
    Returns:
        True if skill feedback exists else False.
    Raises:
        None
    """
    with uow:
        skill_feedback = list(uow.session.execute(
            'SELECT liked FROM skill_feedback WHERE skill_name = :skill_name AND candidate_id = :candidate_id',
            dict(skill_name=payload['skill_name'], candidate_id=payload['candidate_id'])
        ))
        return True if len(skill_feedback) > 0 else False

def fetch_skill_recommendations(candidate_id: str, tenant_id: str, ds_services: DSController, uow: PathfinderSQLUoW):
    with uow:
        project_skills = []
        titles = []
        role = ''
        interested_skills = list(uow.session.execute(
            "SELECT CAST(id AS VARCHAR) AS id, skill_name FROM candidate_interested_skills WHERE"
            " candidate_id = :candidate_id AND active = TRUE",
            dict(candidate_id=candidate_id)
        ))
        interested_skills_list = []
        if len(interested_skills) > 0:
            for skill in interested_skills:
                interested_skills_list.append(str(skill.skill_name).lower())

        _skills_list_len, primary_skills, secondary_skills = get_primary_secondary_skills(
            candidate_id, uow, ds_services
        )
        if _skills_list_len == 0:
            return {'response': False, 'message': 'No skills found on profile'}

        if len(primary_skills) == 0 or len(secondary_skills) == 0:
            return {'response': False, 'message': 'Too few skills found on profile'}

        project_skill_result = fetch_project_skills_by_candidate(candidate_id, uow)
        if project_skill_result['response']:
            project_skills = project_skill_result['project_skills']
        else:
            return {'response': False, 'message': 'No Projects found on profile'}

        titles_list = uow.session.execute(
            "SELECT titles FROM applicable_titles WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ).first()

        if titles_list is not None:
            titles = titles_list.titles

        fetch_role = EntityService.get_role_by_candidate_id(candidate_id, uow)
        if fetch_role is not None:
            role = fetch_role.role
            titles.append(fetch_role.title)

        skill_recommendations = ds_services.fetch_skill_recommendations({
            'primary_skills': primary_skills,
            'secondary_skills': secondary_skills,
            'project_skills': project_skills,
            'titles': titles,
            'role': role
        }, tenant_id)

        if skill_recommendations['response']:
            # get all skill_feedback by user which matches with recommended skills
            _recommended_skills = tuple([skill['skill_name'] for skill in skill_recommendations['recommendations']])
            _skill_feedback = []
            if len(_recommended_skills) > 0:
                _skill_feedback = list(uow.session.execute(
                    """
                    SELECT DISTINCT ON (skill_name) skill_name, liked 
                    FROM skill_feedback 
                    WHERE skill_name IN :skill_names AND candidate_id = :candidate_id
                    """,
                    dict(skill_names=_recommended_skills, candidate_id=candidate_id)
                ))
            feedback = {_skill.skill_name: _skill.liked for _skill in _skill_feedback}

            skills = []
            for skill in skill_recommendations['recommendations']:
                temp = {
                    'courses_count': 3,
                    'interested': False,
                    'skill_name': skill['skill_name'],
                    'trending': True,
                    'feedback': {
                        'action_performed': False,
                        'liked': False
                    }
                }
                if skill['skill_name'].lower() in interested_skills_list:
                    temp['interested'] = True

                # if recommended skill exists in feedback and is negative feedback, don't add in skills.
                if skill['skill_name'] in feedback:
                    if feedback[skill['skill_name']] is False:
                        continue

                    temp['feedback']['action_performed'] = True
                    temp['feedback']['liked'] = feedback[skill['skill_name']]

                skills.append(temp)
            return {
                'response': True,
                'results': skills
            }
        else:
            return {'response': False, 'message': 'Unable to fetch skill recommendations'}


def fetch_skills_trends_for_skill(skill: str, ds_services: DSController):
    payload = {'skills': [skill]}
    skill_trends_response = ds_services.fetch_skill_trend(payload)
    return skill_trends_response


def fetch_skill_trends(skills: List[str], ds_services: DSController) -> dict:
    """
    It will fetch trend of skills

    Parameters:
        skills (List): This is a request object.
        ds_services (DSController): Data Science Controller.
    Returns:
        response:
            {str: bool}, eg. {'java': True, 'php': False}
    Raises:
        None
    """
    payload = {'skills': skills}
    _skills_trend = ds_services.fetch_skill_trend(payload)

    skills_trend = dict()
    if _skills_trend['response']:
        if len(_skills_trend['trends']) > 0:
            skills_trend = {skill['skill_name']: skill['trending'] for skill in _skills_trend['trends']}
    return skills_trend


def check_candidate_interested_career_path_by_id(candidate_id: str, role_id: str, uow: PathfinderSQLUoW):
    with uow:
        # @ [PF-2335]
        query_dict = {"candidate_id":candidate_id}
        query = """SELECT CAST(role_id AS VARCHAR) AS role_id FROM express_interest_role WHERE
                    candidate_id = :candidate_id AND active = true"""
        if role_id:
            query += " AND role_id = :role_id"
            query_dict.update(role_id=role_id)
        fetch_candidate_career_path = list(uow.session.execute(query, query_dict))

        if fetch_candidate_career_path:
            return {'response': True, 'role_ids': [each.role_id for each in fetch_candidate_career_path]}
        else:
            return {'response': False}


def fetch_career_path_for_current_role(candidate_id: str, ds_services: DSController, uow: PathfinderSQLUoW,
                                       tenant_id: str):
    with uow:
        fetch_role = uow.session.execute(
            "SELECT r.role_name as role, c.role_id, CAST(rp.id AS VARCHAR) AS preferences_id FROM candidate c"
            " INNER JOIN role r ON CAST(c.role_id AS UUID)=r.id INNER JOIN preferences rp ON"
            " c.candidate_id = rp.candidate_id WHERE c.candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ).first()
        if fetch_role is not None:
            role = fetch_role.role
            preferences_id = fetch_role.preferences_id
        else:
            return {'response': False, 'message': 'Unable to fetch career path'}
        career_path_response = ds_services.fetch_career_path_by_role(role, tenant_id)
        if career_path_response['response']:
            # Role Preference Check
            total_role_preferences = list(uow.session.execute(
                "SELECT CAST(role_id AS VARCHAR) FROM role_preferences WHERE preferences_id = :preferences_id",
                dict(preferences_id=preferences_id)
            ))
            role_preferences = [role['role_id'] for role in total_role_preferences]
            roles = []
            role_skills = {}
            for role in career_path_response['career_paths']:
                roles.append(role.lower())
                role_skill_response = ds_services.fetch_role_to_skills_mapping(role, [], tenant_id, skill_count=10)
                if role_skill_response['response']:
                    if len(role_skill_response['skills']) > 0:
                        role_skills[role] = [skill.lower() for skill in role_skill_response['skills']]

            role_results = list(uow.session.execute(
                "SELECT role_name, role_id, CAST(id AS VARCHAR) AS id, cast(grade_id AS VARCHAR) as grade_id,"
                " cast(job_family_id AS VARCHAR) as job_family_id FROM role WHERE"
                " LOWER(role_name) IN :roles", dict(roles=tuple(roles))
            ))

            # Grade Preference Check
            total_grade_preferences = list(uow.session.execute(
                "SELECT CAST(grade_id AS VARCHAR) as grade_id FROM grade_preferences WHERE preferences_id"
                " = :preferences_id",
                dict(preferences_id=preferences_id)
            ))
            grade_preferences = [grade['grade_id'] for grade in total_grade_preferences]

            # Skills Preference Check
            total_skill_preferences = list(uow.session.execute(
                "SELECT skill_name FROM skill_preferences WHERE preferences_id = :preferences_id",
                dict(preferences_id=preferences_id)
            ))
            skill_preferences = [skill['skill_name'].lower() for skill in total_skill_preferences]

            # Function Preference Check
            total_function_preferences = list(uow.session.execute(
                "SELECT CAST(function_id AS VARCHAR) FROM function_preferences WHERE preferences_id = :preferences_id",
                dict(preferences_id=preferences_id)
            ))
            function_preferences = [function_details['function_id'] for function_details in total_function_preferences]

            get_career_bookmarks = list(uow.session.execute(
                "SELECT CAST(role_id AS VARCHAR) FROM bookmark_career_path WHERE candidate_id = :candidate_id",
                dict(candidate_id=candidate_id)
            ))
            bookmarked_careers = []
            if len(get_career_bookmarks) > 0:
                for bkmark in get_career_bookmarks:
                    bookmarked_careers.append(bkmark.role_id)

            check_candidate_interest = check_candidate_interested_career_path_by_id(candidate_id, "", uow)
            interested_roles = list()
            express_interest = True
            total_preferences = len(role_preferences + grade_preferences + skill_preferences)
            if check_candidate_interest['response']:
                interested_roles = check_candidate_interest['role_ids']
                express_interest = False

            if len(role_results) > 0:
                results = []
                for role in role_results:
                    title_change_check = uow.session.execute(
                        """
                        SELECT title FROM candidate_role_skills 
                        WHERE candidate_id = :candidate_id
                              AND role_id = :role_id""",
                        dict(candidate_id=candidate_id, role_id=role['id'])
                    ).first()

                    title_change = False
                    if title_change_check is not None:
                        if title_change_check.title != '':
                            title_change = True

                    preferences_match = 0
                    role_match = 'Good Match'
                    if role['id'] in role_preferences:
                        preferences_match += 1
                    if role['grade_id'] in grade_preferences:
                        preferences_match += 1
                    fetch_function_id = uow.session.execute(
                        "SELECT CAST(f.id AS VARCHAR) AS function_id FROM function f INNER JOIN job_family jf ON"
                        " f.short_name = jf.job_family_id WHERE jf.id = :job_family_id",
                        dict(job_family_id=role['job_family_id'])
                    ).first()
                    function_id = None
                    if fetch_function_id is not None:
                        function_id = fetch_function_id.function_id
                    if function_id in function_preferences:
                        preferences_match += 1
                    try:
                        check_skills_prefs = set(role_skills[role['role_name']]).intersection(set(skill_preferences))
                        if len(list(check_skills_prefs)) > 0:
                            preferences_match += 1
                    except KeyError:
                        pass
                    if preferences_match >= 2:
                        role_match = 'Strong Match'
                    if preferences_match > 0 and preferences_match < 2:
                        role_match = 'Good Match'
                    if preferences_match == 0:
                        role_match = None

                    bookmark = False
                    if role['id'] in bookmarked_careers:
                        bookmark = True

                    temp = dict()
                    temp['role_name'] = role['role_name']
                    temp['role_id'] = role['role_id']
                    temp['id'] = role['id']
                    temp['trending'] = fetch_role_trends(role['id'], uow)
                    temp['role_match'] = role_match
                    temp['bookmark'] = bookmark
                    temp['title_check'] = title_change
                    temp['preferences_match'] = preferences_match
                    temp['total_preferences'] = total_preferences
                    temp['express_interest'] = express_interest
                    temp['express_interest_status'] = "Interested"
                    temp['interested_role'] = True if role['id'] in interested_roles else False
                    results.append(temp)
                return {'response': True, 'results': results}
            else:
                return {'response': False, 'message': 'Unable to fetch career path'}
        else:
            return {'response': False, 'message': 'Unable to fetch career path'}


def fetch_career_path_predictions(
        candidate_id: str, current_role: str, aspired_role: str, ds_services: DSController,
        uow: PathfinderSQLUoW, tenant_id: str
):
    with uow:
        fetch_role = uow.session.execute(
            "SELECT r.role_name as role, c.role_id, CAST(rp.id AS VARCHAR) AS preferences_id FROM candidate c"
            " INNER JOIN role r ON CAST(c.role_id AS UUID)=r.id INNER JOIN preferences rp ON"
            " c.candidate_id = rp.candidate_id WHERE c.candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ).first()
        if fetch_role is not None:
            role = fetch_role.role
            preferences_id = fetch_role.preferences_id
        else:
            return {'response': False, 'message': 'Unable to fetch career path'}
        paths = []
        career_predictions = ds_services.fetch_career_predictions(current_role, aspired_role)
        if career_predictions['response']:
            if len(career_predictions['career_paths']) > 0:
                total_role_preferences = list(uow.session.execute(
                    "SELECT CAST(role_id AS VARCHAR) FROM role_preferences WHERE preferences_id = :preferences_id",
                    dict(preferences_id=preferences_id)
                ))
                role_preferences = [role['role_id'] for role in total_role_preferences]
                # Grade Preference Check
                total_grade_preferences = list(uow.session.execute(
                    "SELECT CAST(grade_id AS VARCHAR) as grade_id FROM grade_preferences WHERE preferences_id"
                    " = :preferences_id",
                    dict(preferences_id=preferences_id)
                ))
                grade_preferences = [grade['grade_id'] for grade in total_grade_preferences]

                total_skill_preferences = list(uow.session.execute(
                    "SELECT skill_name FROM skill_preferences WHERE preferences_id = :preferences_id",
                    dict(preferences_id=preferences_id)
                ))
                skill_preferences = [skill['skill_name'].lower() for skill in total_skill_preferences]

                get_career_bookmarks = list(uow.session.execute(
                    "SELECT CAST(role_id AS VARCHAR) FROM bookmark_career_path WHERE candidate_id = :candidate_id",
                    dict(candidate_id=candidate_id)
                ))
                bookmarked_careers = []
                if len(get_career_bookmarks) > 0:
                    for bkmark in get_career_bookmarks:
                        bookmarked_careers.append(bkmark.role_id)

                check_candidate_interest = check_candidate_interested_career_path_by_id(candidate_id, "", uow)
                interested_roles = list()
                express_interest = True
                total_preferences = len(role_preferences + grade_preferences + skill_preferences)
                if check_candidate_interest['response']:
                    interested_roles = check_candidate_interest['role_ids']
                    express_interest = False

                role_details = {}
                for careers in career_predictions['career_paths']:
                    roles = []
                    role_skills = {}

                    for role in careers:
                        roles.append(role)
                        role_skill_response = ds_services.fetch_role_to_skills_mapping(role, [], tenant_id, skill_count=10)
                        if role_skill_response['response']:
                            if len(role_skill_response['skills']) > 0:
                                role_skills[role] = [skill.lower() for skill in role_skill_response['skills']]

                    role_results = list(uow.session.execute(
                        "SELECT role_name, role_id, CAST(id AS VARCHAR) AS id, cast(grade_id AS VARCHAR) as grade_id"
                        " FROM role WHERE role_name IN :roles", dict(roles=tuple(roles))
                    ))
                    if len(role_results) > 0:
                        for role in role_results:
                            role_details[str(role['role_name']).lower()] = dict(role)

                for careers_paths in career_predictions['career_paths']:
                    results = []
                    for role_name in careers_paths:
                        try:
                            role = role_details[role_name.lower()]
                        except KeyError:
                            continue

                        title_change_check = uow.session.execute(
                            """
                            SELECT title FROM candidate_role_skills 
                            WHERE candidate_id = :candidate_id
                                  AND role_id = :role_id""",
                            dict(candidate_id=candidate_id, role_id=role['id'])
                        ).first()

                        title_change = False
                        if title_change_check:
                            if title_change_check.title != '':
                                title_change = True

                        preferences_match = 0
                        role_match = 'Good Match'
                        if role['id'] in role_preferences:
                            preferences_match += 1
                        if role['grade_id'] in grade_preferences:
                            preferences_match += 1
                        try:
                            check_skills_prefs = set(role_skills[role['role_name']]).intersection(
                                set(skill_preferences))
                            if len(list(check_skills_prefs)) > 0:
                                preferences_match += 1
                        except KeyError:
                            pass
                        if preferences_match >= 2:
                            role_match = 'Strong Match'
                        if preferences_match > 0 and preferences_match < 2:
                            role_match = 'Good Match'
                        if preferences_match == 0:
                            role_match = None

                        bookmark = False
                        if role['id'] in bookmarked_careers:
                            bookmark = True

                        temp = dict()
                        temp['role_name'] = role['role_name']
                        temp['role_id'] = role['role_id']
                        temp['id'] = role['id']
                        temp['trending'] = fetch_role_trends(role['id'], uow)
                        temp['role_match'] = role_match
                        temp['bookmark'] = bookmark
                        temp['title_check'] = title_change
                        temp['preferences_match'] = preferences_match
                        temp['total_preferences'] = total_preferences
                        temp['express_interest'] = express_interest
                        temp['express_interest_status'] = "Interested"
                        temp['interested_role'] = True if role['id'] in interested_roles else False
                        results.append(temp)

                    if len(results) > 0:
                        paths.append(results)

                return {'response': True, 'results': paths}
            else:
                return {'response': False, 'message': 'Unable to fetch career predictions'}
        else:
            return {'response': False, 'message': 'Unable to fetch career predictions'}


def fetch_role_trends(role_id: str, uow: PathfinderSQLUoW):
    with uow:
        fetch_line_chart = list(uow.session.execute(
            "SELECT to_char(posted_date, 'MM'), count(*) as job_count FROM job WHERE role_id = :role_id"
            " GROUP BY to_char(posted_date, 'MM') ORDER BY to_char(posted_date, 'MM')",
            dict(role_id=role_id)
        ))
        trend = []
        if len(fetch_line_chart) > 0:
            for row in fetch_line_chart:
                trend.append(row['job_count'])
            if sorted(trend) == trend:
                if len(trend) > 1:
                    return True
                else:
                    return False
            else:
                return False
        else:
            return None


def fetch_role_to_skill_mappings(role_name: str, candidate_id: str, ds_services: DSController,
                                 uow: PathfinderSQLUoW, tenant_id: str):
    with uow:
        role_skill_response = ds_services.fetch_role_to_skills_mapping(role_name, [], tenant_id, skill_count=10)
        results = []
        if role_skill_response['response']:
            if len(role_skill_response['skills']) > 0:
                formatted_skills = [skill.lower() for skill in role_skill_response['skills']]
                matching_skills = list(uow.session.execute(
                    "SELECT name FROM skill where candidate_id = :candidate_id AND lower(name) IN :skills",
                    dict(candidate_id=candidate_id, skills=tuple(formatted_skills))
                ))
                matching_skills_list = [str(skill.name).lower() for skill in matching_skills]
                for skill in role_skill_response['skills']:
                    temp = dict()
                    temp['skill_name'] = skill
                    skill_trend_response = fetch_skills_trends_for_skill(skill, ds_services)
                    temp['trending'] = False
                    if skill_trend_response['response']:
                        if len(skill_trend_response['trends']) > 0:
                            temp['trending'] = skill_trend_response['trends'][0]['trending']
                    if skill.lower() in matching_skills_list:
                        temp['skill_match'] = True
                    else:
                        temp['skill_match'] = False
                    skill_feedback = uow.session.execute(
                        """SELECT liked FROM skill_feedback  WHERE candidate_id = :candidate_id AND
                         skill_name = :skill_name""", dict(candidate_id=candidate_id, skill_name=skill)
                    ).first()
                    if skill_feedback is not None:
                        liked = skill_feedback.liked
                        action_performed = False
                        if liked is not None:
                            action_performed = True

                        temp['feedback'] = {'action_performed': action_performed, 'liked':liked}
                    else:
                        temp['feedback'] = {'action_performed': False, 'liked': False}
                    results.append(temp)
                title = None
                title_fetch = uow.session.execute(
                    """SELECT crs.title FROM candidate_role_skills crs INNER JOIN role r ON r.id = crs.role_id 
                    WHERE crs.candidate_id = :candidate_id and r.role_name = :role_name""",
                    dict( candidate_id=candidate_id, role_name=role_name)
                ).first()
                if title_fetch is not None:
                    title = title_fetch.title
                return {'response': True, 'results': results, 'title': title}
            else:
                return {'response': False, 'message': 'No Skills found for given Role', 'results': results}
        else:
            return {'response': False, 'message': 'Unable to fetch Skills based on Role', 'results': results}


def get_bookmarked_jobs(candidate_id: str, uow: PathfinderSQLUoW):
    """
        This is the method to fetch all bookmarked jobs for specific candidate
    """
    with uow:
        bookmarked_jobs = list(uow.session.execute(
            'select job_id, candidate_id, update_time FROM bookmark WHERE candidate_id = :candidate_id',
            dict(candidate_id=candidate_id)
        ))
        return bookmarked_jobs


def update_bookmark_on_jobs(candidate_id: str, jobs: List[dict], uow: PathfinderSQLUoW):
    """
    Added bookmarked and bookmarked id to each job['card_details']

    Parameters:
        candidate_id (str): candidate id.
        jobs (List[dict]): List of jobs.
        uow (PathfinderSQLUoW): Pathfinder sql uow.
    Returns:
        List of jobs.
    Raises:
        None
    """
    fetch_bookmark = list(uow.session.execute(
        "SELECT CAST(id AS VARCHAR) AS bookmark_id, job_id from bookmark where candidate_id = :candidate_id",
        dict(candidate_id=candidate_id)
    ))
    bookmarked_jobs = {}
    if len(fetch_bookmark) > 0:
        for bookmark in fetch_bookmark:
            bookmarked_jobs[str(bookmark[1])] = {'bookmarked': True, 'bookmark_id': bookmark[0]}

    for job in jobs:
        if bookmarked_jobs.get(job['job_id'], False) is False:
            job['card_details']['bookmarked'] = False
            job['card_details']['bookmark_id'] = None
        else:
            job['card_details']['bookmarked'] = bookmarked_jobs[str(job['job_id'])]['bookmarked']
            job['card_details']['bookmark_id'] = bookmarked_jobs[str(job['job_id'])]['bookmark_id']


def fetch_all_jobs_based_on_role(role_id: str, uow: PathfinderSQLUoW,\
        candidate_id: str=None, tenant_id: str=None, rules_services: RulesController=None):
    with uow:
        if candidate_id and tenant_id:
            results = list(uow.session.execute(
                "SELECT * from(SELECT jb.job_id, jb.title as job_title, jb.apply_by, jb.posted_date, loc.city, loc.country,"
                " acc.account_name, prj.name as project_name, jb.open_positions, jb.hot_job"
                " FROM job jb "
                " INNER JOIN location loc ON jb.location_id=loc.id INNER JOIN account acc ON"
                " jb.account_id=acc.id INNER JOIN project_job prj ON jb.project_id=prj.id"
                " WHERE role_id=:role_id LIMIT 20 ) role_jobs"
                " LEFT JOIN (select job_id as ap_job_id, candidate_id,"
                " application_status, applied_on from applications WHERE candidate_id=:candidate_id"
                " UNION "
                " select job_id as ap_job_id, candidate_id, application_status, applied_on from"
                " candidate_application_custom CAC where CAC.candidate_id=:candidate_id"
                " UNION"
                " select job_id as ap_job_id, candidate_id, 'expressed_interest' as application_status,"
                " applied_on from express_interest"
                " WHERE candidate_id=:candidate_id) ap"
                " ON role_jobs.job_id = ap.ap_job_id",
                dict(role_id=role_id, candidate_id=candidate_id)
            ))
        else:
            results = list(uow.session.execute(
                "SELECT jb.job_id, jb.title as job_title, jb.apply_by, jb.posted_date, loc.city, loc.country,"
                " acc.account_name, prj.name as project_name, jb.open_positions, jb.hot_job FROM job jb"
                " INNER JOIN location loc ON jb.location_id=loc.id INNER JOIN account acc ON"
                " jb.account_id=acc.id INNER JOIN project_job prj ON jb.project_id=prj.id WHERE"
                " role_id = :role_id LIMIT 20",
                dict(role_id=role_id)
            ))

        jobs = []
        job_ids = set()
        applied_on = {}

        for r in results:
            r = dict(r)
            jobs.append(r)
            job_ids.add(r.get('job_id', ''))
            if r.get('applied_on', None) is not None:
                applied_on.setdefault(r.get('job_id'), set()).add(r.get('applied_on').strftime("%Y-%m-%d %H:%M:%S"))

        #Add rules engine check for career progression
        re_jobs = {}
        re_check = False
        if candidate_id:
            re_jobs =rules_services.get_filtered_jobs_list_for_recommendation(list(job_ids),
                    candidate_id=candidate_id,
                    results_size=len(job_ids),
                    source_fields=[],
                    tenant_id=tenant_id)

            re_check = True if re_jobs.get('response', False) else False
            re_jobs = {j['job_id']:j['messages'] for j in re_jobs['results']} if re_jobs.get('response', False) else {}

        complete_job_results = []
        today = datetime.date(datetime.today())

        applicants = {}
        if len(job_ids) > 1:
            applicants = uow.session.execute("SELECT job_id, count(*) AS applicants_count FROM applications WHERE job_id IN :job_ids group by job_id", dict(job_ids=tuple(job_ids)))
        elif len(job_ids) == 1:
            applicants = uow.session.execute("SELECT job_id, count(*) AS applicants_count FROM applications WHERE job_id = :job_ids group by job_id", dict(job_ids=tuple(job_ids)[0]))
        applicants = { dict(r).get('job_id'):dict(r).get('applicants_count') for r in applicants} if applicants else {}

        for job in jobs:
            if candidate_id and tenant_id and job['job_id'] in applied_on:
                if max(applied_on.get(job['job_id'])) != job.get('applied_on').strftime("%Y-%m-%d %H:%M:%S"):
                    continue

            can_apply = False if job.get('application_status') in ['applied','proposed to IWO', 'approval_pending', 'expressed_interest'] or\
                        len(re_jobs.get(job['job_id'], []))>=1 else True

            temp = {
                'job_id': job['job_id'],
                'card_details': job,
                'smart_jobs_features': {},
                'can_apply' : can_apply,
                'status' : job.get('application_status') if not can_apply else None,
                'policy_response': re_jobs.get(job['job_id'], []),
                're_check': re_check
            }
            temp['card_details']['applicants_count'] = applicants.get(job.get('job_id'), 0)
            delta_days = None
            if temp['card_details']['posted_date'] is not None:
                delta_days = today - temp['card_details']['posted_date']
                temp['card_details']['posted_days'] = str(delta_days.days) + ' Days Ago'

            apply_by = None
            if temp['card_details']['apply_by'] is not None:
                apply_by_days = temp['card_details']['apply_by'] - today
                temp['card_details']['days_left'] = apply_by_days.days

            temp['card_details']['posted_date'] = datetime.strftime(temp['card_details']['posted_date'], '%d-%b-%Y') if temp['card_details']['posted_date'] else None
            temp['card_details']['applied_on'] = job['applied_on'].strftime("%Y-%m-%d") if job.get('applied_on') else None
            del temp['card_details']['apply_by']
            del temp['card_details']['job_id']
            temp['smart_jobs_features'] = {}
            temp['smart_jobs_features']['match'] = 'Strong Match'
            temp['smart_jobs_features']['count_of_matching_skills'] = 5
            temp['smart_jobs_features']['hot_job'] = temp['card_details']['hot_job']
            del temp['card_details']['hot_job']
            if delta_days.days < 15:
                temp['smart_jobs_features']['new_job'] = True
            else:
                temp['smart_jobs_features']['new_job'] = False
            complete_job_results.append(temp)
        uow.session.close()
        if len(complete_job_results) > 0:
            if candidate_id and tenant_id:
                complete_job_results = check_application_withdraw_check(complete_job_results, candidate_id, tenant_id, uow)
            return {
                'response': True,
                'results': complete_job_results
            }
        else:
            return {
                'response': False,
                'message': 'No Jobs found for given Role',
                'results': complete_job_results
            }

def fetch_interested_skills(candidate_id: str, ds_services: DSController, uow: PathfinderSQLUoW):
    with uow:
        _interested_skills = list(uow.session.execute(
            """SELECT CAST(id AS VARCHAR) AS id, skill_name, acquired 
            FROM candidate_interested_skills
            WHERE candidate_id = :candidate_id AND active = TRUE
            """, dict(candidate_id=candidate_id)
        ))
        if len(_interested_skills) > 0:
            interested_skills = [skill.skill_name for skill in _interested_skills]
            skills_list = EntityService.get_all_skill_names_by_candidate_id(candidate_id, uow)
            skills_trend = fetch_skill_trends(interested_skills, ds_services)

            return_results = []
            for skill in _interested_skills:
                skill_name = skill.skill_name
                temp = {
                    'id': skill.id,
                    'skill_name': skill.skill_name,
                    'acquired': True if str(skill.skill_name).lower() in skills_list else False,
                    'trending': True if skill_name in skills_trend and skills_trend[skill_name] else False
                }
                return_results.append(temp)
            return {
                'response': True,
                'total_interested_count': len(return_results),
                'results': return_results
            }
        else:
            return {'response': False, 'message': 'Unable to fetch Interested Skills'}


def get_interested_skills_by_skill_name(
        skill_name: str, candidate_id: str, ds_services: DSController, uow: PathfinderSQLUoW
):
    with uow:
        fetch_interested_skills_list = uow.session.execute(
            "SELECT CAST(id AS VARCHAR) AS id, skill_name, acquired FROM candidate_interested_skills WHERE"
            " candidate_id = :candidate_id AND active = TRUE",
            dict(candidate_id=candidate_id, skill_name=skill_name)
        ).first()
        if fetch_interested_skills_list is not None:
            temp = dict()
            temp['skill_name'] = fetch_interested_skills_list.skill_name
            skill_trend = False
            skill_trend_response = fetch_skills_trends_for_skill(fetch_interested_skills_list.skill_name, ds_services)
            if skill_trend_response['response']:
                if len(skill_trend_response['trends']) > 0:
                    skill_trend = skill_trend_response['trends'][0]['trending']
            temp['trending'] = skill_trend
            temp['courses_count'] = 5
            temp['acquired'] = fetch_interested_skills_list.acquired
            temp['id'] = fetch_interested_skills_list.id
            return {
                'response': True,
                'result': temp
            }
        else:
            return {'response': False, 'message': 'Unable to find the skill'}


def fetch_current_candidate_status(candidate_id: str, ds_services: DSController, uow: PathfinderSQLUoW, tenant_id: str):
    with uow:
        candidate_status = uow.session.execute(
            """SELECT r.role_name FROM candidate c INNER JOIN role r ON CAST(c.role_id AS UUID)=r.id WHERE
            candidate_id = :candidate_id""", dict(candidate_id=candidate_id)
        ).first()
        if candidate_status is None:
            raise TdpException(TEM.CANDIDATE_ROLE_NOT_FOUND, TEC.CANDIDATE_ROLE_NOT_FOUND)

        current_role = candidate_status.role_name
        skills_list = EntityService.get_all_skill_names_by_candidate_id(candidate_id, uow)
        specialization_count = len(get_specialization_by_id(candidate_id, ds_services, uow))

        acquired_skills = list(uow.session.execute(
            """SELECT skill_name FROM candidate_interested_skills WHERE candidate_id = :candidate_id
            and active = TRUE """, dict(candidate_id=candidate_id)
        ))
        acquired_count = 0
        if len(acquired_skills) > 0:
            for skill in acquired_skills:
                if str(skill.skill_name).lower() in skills_list:
                    acquired_count += 1

        course_completed = uow.session.execute(
            """SELECT count(*) as course_count FROM candidate_courses WHERE candidate_id = :candidate_id AND
            completed = True """, dict(candidate_id=candidate_id)
        ).first()
        course_count = 0
        if course_completed is not None:
            course_count = course_completed.course_count

        total_skills = 0
        role_skills = fetch_role_to_skill_mappings(current_role, candidate_id, ds_services, uow, tenant_id)
        if role_skills['response']:
            total_skills = len(role_skills['results'])

        return {
            'current_role': current_role,
            'specialization_acquired': specialization_count,
            'skills_acquired': acquired_count,
            'total_skills': total_skills,
            'courses_completed': course_count
        }


def fetch_interested_roles(candidate_id: str, uow: PathfinderSQLUoW):
    with uow:
        fetch_role = uow.session.execute(
            "SELECT CAST(r.id AS VARCHAR) AS id, r.role_name FROM express_interest_role ei INNER JOIN role r ON "
            "ei.role_id = r.id WHERE ei.candidate_id = :candidate_id AND active = TRUE",
            dict(candidate_id=candidate_id)
        ).first()
        course_completed = uow.session.execute(
            "SELECT count(*) as course_count FROM candidate_courses WHERE candidate_id = :candidate_id AND"
            " completed = True ",
            dict(candidate_id=candidate_id)
        ).first()
        courses_completed_count = 0
        if course_completed is not None:
            courses_completed_count = course_completed.course_count
        if fetch_role is not None:
            role_dict = {
                'role_name': str(fetch_role.role_name).strip(),
                'courses_count': courses_completed_count
            }
            return {
                'response': True,
                'results': [role_dict],
                'role_id': fetch_role.id
            }
        else:
            return {'response': False, 'message': 'Unable to fetch Roles'}


def fetch_bookmarked_career_path(candidate_id: str, ds_services: DSController, uow: PathfinderSQLUoW):
    with uow:
        candidate = uow.session.execute(
            "SELECT r.role_name FROM candidate c INNER JOIN role r ON CAST(c.role_id AS UUID)=r.id WHERE"
            " candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ).first()
        if candidate is None:
            return {'response': False, 'message': 'Unable to fetch bookmarked career path'}
        current_role = candidate.role_name
        bookmarked_career = list(uow.session.execute(
            "SELECT CAST(id AS VARCHAR) AS id, role_name from bookmark_career_path WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        results = []
        if len(bookmarked_career) > 0:
            for career in bookmarked_career:
                career_predictions = ds_services.fetch_career_predictions(current_role, career.role_name)
                if career_predictions['response']:
                    if len(career_predictions['career_paths']) > 0:
                        temp = dict()
                        temp['current_role'] = current_role
                        temp['path'] = [career_predictions['career_paths'][0]]
                        temp['desired_role'] = career.role_name
                        temp['career_path_id'] = career.id
                        temp['courses_count'] = 3
                        results.append(temp)
            if len(results) > 0:
                return {
                    'response': True,
                    'results': results
                }
            else:
                return {'response': False, 'message': 'Unable to fetch bookmarked career path'}
        else:
            return {'response': False, 'message': 'Unable to fetch bookmarked career path'}


def fetch_career_stats(candidate_id: str, role_id: str, ds_services: DSController,
                       uow: PathfinderSQLUoW, tenant_id: str):
    with uow:
        fetch_line_chart = list(uow.session.execute(
            "SELECT to_char(posted_date, 'mon-YYYY') AS month, count(*) as job_count FROM job WHERE role_id = :role_id"
            " GROUP BY to_char(posted_date, 'mon-YYYY')",
            dict(role_id=role_id)
        ))
        line_chart_labels = []
        line_chart_data = []
        if len(fetch_line_chart) > 0:
            for row in fetch_line_chart:
                line_chart_labels.append(row['month'])
                line_chart_data.append(row['job_count'])
        candidates_on_similar_path = 0
        fetch_express_interest = uow.session.execute(
            "SELECT count(*) AS candidates_with_role FROM express_interest_role WHERE role_id = :role_id",
            dict(role_id=role_id)
        ).first()
        if fetch_express_interest is not None:
            candidates_on_similar_path = fetch_express_interest.candidates_with_role
        fetch_candidates_with_such_role = uow.session.execute(
            "SELECT count(*) AS candidates_with_role FROM candidate WHERE role_id = :role_id",
            dict(role_id=role_id)
        ).first()
        candidates_with_desired_role = 0
        if fetch_candidates_with_such_role is not None:
            candidates_with_desired_role = fetch_candidates_with_such_role.candidates_with_role
        jobs_available = 0
        fetch_jobs_count = uow.session.execute(
            "SELECT count(*) AS jobs_count FROM job WHERE role_id = :role_id",
            dict(role_id=role_id)
        ).first()
        if fetch_jobs_count is not None:
            jobs_available = fetch_jobs_count.jobs_count

        fetch_preferences = uow.session.execute(
            "SELECT CAST(id AS VARCHAR) AS id FROM preferences WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ).first()

        fetch_role_name = uow.session.execute(
            "SELECT r.role_name, r.grade_id, g.level, g.exp_min, g.exp_max, g.grade_code, r.job_family_id FROM role r "
            "LEFT JOIN grade g ON r.grade_id=g.id WHERE r.id = :id",
            dict(id=role_id)
        ).first()
        role_name = fetch_role_name.role_name
        preferences_id = fetch_preferences.id
        grade_id = fetch_role_name.grade_id
        job_family_id = fetch_role_name.job_family_id
        grade_level = fetch_role_name.level if fetch_role_name.level is not None else 1
        grade_code = fetch_role_name.grade_code if fetch_role_name.grade_code is not None else ''
        grade_exp_min = fetch_role_name.exp_min if fetch_role_name.exp_min else 1
        grade_exp_max = fetch_role_name.exp_max if fetch_role_name.exp_max else 1

        role_skill_response = ds_services.fetch_role_to_skills_mapping(role_name, [], tenant_id, skill_count=10)

        skill_check = 0
        skill_check_flag = 0
        aspired_role_skills_list = []
        if role_skill_response['response']:
            skills = [skill for skill in role_skill_response['skills']]
            aspired_role_skills_list = [skill.lower() for skill in role_skill_response['skills']]
            if len(skills) > 0:
                check_skill_preference = uow.session.execute(
                    "SELECT count(*) as sk_pref_count from skill_preferences WHERE preferences_id = :preferences_id AND"
                    " skill_name IN :skills",
                    dict(preferences_id=preferences_id, skills=tuple(skills))
                ).first()
                skill_check = check_skill_preference.sk_pref_count
                if skill_check >= 0:
                    skill_check_flag = 1

        role_check_flag = 0
        check_role_preferences = uow.session.execute(
            "SELECT count(*) as role_pref_count FROM role_preferences WHERE preferences_id = :preferences_id AND role_id = :role_id",
            dict(preferences_id=preferences_id, role_id=role_id)
        ).first()
        if check_role_preferences.role_pref_count >= 1:
            role_check_flag = 1

        grade_check_flag = 0
        check_grade_preferences = uow.session.execute(
            "SELECT count(*) as grade_pref_count FROM grade_preferences WHERE preferences_id = :preferences_id AND grade_id = :grade_id",
            dict(preferences_id=preferences_id, grade_id=grade_id)
        ).first()
        if check_grade_preferences.grade_pref_count >= 1:
            grade_check_flag = 1

        fetch_function_id = uow.session.execute(
            "SELECT CAST(f.id AS VARCHAR) AS function_id FROM function f INNER JOIN job_family jf ON"
            " f.short_name = jf.job_family_id WHERE jf.id = :job_family_id",
            dict(job_family_id=job_family_id)
        ).first()
        function_id = None
        if fetch_function_id is not None:
            function_id = fetch_function_id.function_id
        function_check_flag = 0
        if function_id is not None:
            check_function_preferences = uow.session.execute(
                "SELECT count(*) as func_pref_count FROM function_preferences WHERE preferences_id = :preferences_id AND "
                "function_id = :function_id",
                dict(preferences_id=preferences_id, function_id=function_id)
            ).first()
            if check_function_preferences.func_pref_count >= 1:
                function_check_flag = 1

        total_match = skill_check_flag + role_check_flag + grade_check_flag + function_check_flag

        if total_match >= 2:
            match = 'Strong Match'
        elif total_match > 0 and total_match < 2:
            match = 'Good Match'
        else:
            match = None

        fetch_candidate_details = uow.session.execute(
            "SELECT g.level, c.total_exp, g.grade_code FROM"
            " candidate c LEFT JOIN grade g ON c.grade_id=g.id"
            " WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ).first()

        fetch_candidate_skills = list(uow.session.execute(
            "SELECT name FROM skill WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        candidate_skills_list = [str(skill.name).lower() for skill in fetch_candidate_skills]
        pie_grade = 0
        pie_skills = 0
        pie_exp = 0
        candidate_current_grade = ''
        role_exp = 0
        candidate_exp = 0
        matched_skills = 0
        if fetch_candidate_details is not None and fetch_candidate_skills is not None:
            # Skill Match Percent Calculation
            combined_skills_list = candidate_skills_list + aspired_role_skills_list
            counter = Counter(combined_skills_list)
            matched_count = 0
            for key, value in counter.items():
                if value > 1:
                    matched_count += 1
            if len(aspired_role_skills_list) > 0:
                pie_skills = math.floor((matched_count / len(aspired_role_skills_list)) * 100)
                if pie_skills > 100:
                    pie_skills = 100

            # Grade Match Percent Calculation
            if fetch_candidate_details.level is not None:
                pie_grade = math.floor((fetch_candidate_details.level / grade_level) * 100)
                if pie_grade > 100:
                    pie_grade = 100

            # Experience Percent Calculation
            exp_average = math.floor((grade_exp_min + grade_exp_max) / 2)
            if fetch_candidate_details.total_exp is not None:
                pie_exp = math.floor((fetch_candidate_details.total_exp / exp_average) * 100)

                if pie_exp > 100:
                    pie_exp = 100

            candidate_current_grade = fetch_candidate_details.grade_code if fetch_candidate_details.grade_code else candidate_current_grade
            role_exp = exp_average
            candidate_exp = fetch_candidate_details.total_exp if fetch_candidate_details.total_exp else ''
            role_skills = len(aspired_role_skills_list)
            matched_skills = matched_count

        return {
            'response': True,
            'candidates_on_similar_path': candidates_on_similar_path,
            'candidates_on_selected_role': candidates_with_desired_role,
            'jobs_available': jobs_available,
            'candidates_reskilling': 0,
            'match': match,
            'line_chart': {
                'labels': line_chart_labels,
                'data': line_chart_data
            },
            'pie_chart': {
                'labels': ['Skills', 'Grade', 'Experience'],
                'data': [
                    [
                        pie_skills,
                        pie_grade,
                        pie_exp
                    ],
                    [
                        [matched_skills, role_skills],
                        [candidate_current_grade, grade_code],
                        [candidate_exp, role_exp]
                    ]
                ]
            }
        }


def fetch_courses_by_skill(skill: str, uow: PathfinderSQLUoW):
    results = courses_controller.fetch_courses_based_on_skill(skill)
    with uow:
        if results.get('results', False) is not False:
            _course_count = {course['course_id']: 0 for course in results['results']}
            if _course_count.keys():
                _check_course_count = list(uow.session.execute(
                    """SELECT count(*) as course_count, course_id FROM courses 
                    WHERE course_id IN :course_ids 
                    GROUP BY course_id""", dict(course_ids=tuple(_course_count.keys()))
                ))
                if _check_course_count:
                    for course in _check_course_count:
                        _course_count[course.course_id] = course.course_count

            for result in results['results']:
                # course_name or image_url or type or course_id or resource url is none then do not insert this record.
                if result['course_name'] is None or result['image_url'] is None or result['resource_url'] is None\
                        or result['type'] is None or result['course_id'] is None:
                    continue
                if result['course_id'] in _course_count and _course_count[result['course_id']] == 0:
                    uow.session.execute(
                        """INSERT INTO courses (id, course_id, course_type, image_url, duration, course_name, provider, resource_url) 
                        VALUES (:id, :course_id, :course_type, :image_url, :duration, :course_name, :provider, :resource_url)""",
                        dict(
                            id=uuid4(),
                            course_id=result['course_id'],
                            course_type=result['type'],
                            image_url=result['image_url'],
                            duration=result['duration'],
                            course_name=result['course_name'],
                            provider=result['provider'],
                            resource_url=result['resource_url']
                        )
                    )
                else:
                    uow.session.execute(
                        """UPDATE courses SET course_type = :course_type,  image_url = :image_url, duration = :duration,
                         course_name = :course_name, provider = :provider, resource_url = :resource_url 
                         WHERE course_id = :course_id""",
                        dict(
                            course_id=result['course_id'],
                            course_type=result['type'],
                            image_url=result['image_url'],
                            duration=result['duration'],
                            course_name=result['course_name'],
                            provider=result['provider'],
                            resource_url=result['resource_url']
                        )
                    )
                uow.commit()
    return results


def fetch_courses_with_list_of_skills(skills: list, uow: PathfinderSQLUoW):
    skill_string = ','.join(skills)
    results = courses_controller.fetch_courses_based_on_skill(skill_string)
    with uow:
        for result in results['results']:
            check_course = uow.session.execute(
                "SELECT count(*) as course_count FROM courses WHERE course_id = :course_id",
                dict(course_id=result['course_id'])
            ).first()
            if check_course.course_count == 0:
                uow.session.execute(
                    "INSERT INTO courses (id, course_id, course_type, image_url, duration, course_name, provider) "
                    "VALUES (:id, :course_id, :course_type, :image_url, :duration, :course_name, :provider)",
                    dict(
                        id=uuid4(),
                        course_id=result['course_id'],
                        course_type=result['type'],
                        image_url=result['image_url'],
                        duration=result['duration'],
                        course_name=result['course_name'],
                        provider=result['provider']
                    )
                )
                uow.commit()
    return results


def fetch_in_progress_courses(candidate_id: str, uow: PathfinderSQLUoW):
    results = []
    with uow:
        result = list(uow.session.execute(
            """SELECT c.course_id, c.course_type, c.course_name, c.image_url, c.duration, cc.skills, c.provider, 
            c.resource_url FROM candidate_courses cc INNER JOIN courses c ON cc.course_id=c.course_id
            WHERE cc.candidate_id = :candidate_id AND completed is false""",
            dict(candidate_id=candidate_id)
        ))
        results = [dict(r) for r in result]
    return results


def fetch_completed_courses(candidate_id: str, uow: PathfinderSQLUoW):
    results = []
    with uow:
        result = list(uow.session.execute(
            """SELECT c.course_id, c.course_type, c.course_name, c.image_url, c.duration, cc.skills, c.provider,
            c.resource_url FROM candidate_courses cc INNER JOIN courses c ON cc.course_id=c.course_id 
            WHERE cc.candidate_id = :candidate_id AND completed is true""",
            dict(candidate_id=candidate_id)
        ))
        results = [dict(r) for r in result]
    return results


def check_job_application(payload: dict, mode: str, uow: PathfinderSQLUoW):
    tenants = app.config['ETC'].get('tenants_require_approval_pending', []) if app.config['APP_MODE'] != 'dev' \
        else eval(app.config['ETC'].get('tenants_require_approval_pending', []))
    with uow:
        if reqparse.request.headers.get('TENANT-ID') in tenants:
            approval_pending_check = uow.session.execute("SELECT application_status FROM candidate_application_custom "
                    " WHERE candidate_id = :candidate_id AND job_id = :job_id ",
                    dict(candidate_id=payload['candidate_id'], job_id=payload['job_id'])
                    ).first()
            if approval_pending_check is not None:
                if approval_pending_check.application_status == 'approval_pending':
                    return True
        result = list(uow.session.execute(
            "SELECT application_status FROM applications WHERE candidate_id = :candidate_id AND job_id = :job_id",
            dict(candidate_id=payload['candidate_id'], job_id=payload['job_id'])
        ))
        if mode == 'applied':
            if result is not None:
                if len(result) > 0:
                    statuses = [status.application_status for status in result]
                    if 'applied' in statuses:
                        return False
                    else:
                        return True
                return True
            else:
                return True
        else:
            if result is not None:
                if len(result) > 0:
                    statuses = [status.application_status for status in result]
                    if 'applied' in statuses:
                        return True
                    else:
                        return False
                return False
            else:
                return False


def fetch_specific_education(payload: dict, uow: PathfinderSQLUoW):
    with uow:
        if payload['location_id'] is None:
            results = uow.session.execute(
                "SELECT CAST(ed.id AS VARCHAR) AS id, ed.candidate_id, ed.institute, ed.course, to_char(ed.start_date,"
                " 'YYYY-MM-DD') AS start_date, to_char(ed.end_date, 'YYYY-MM-DD') AS end_date,"
                " CAST(ed.location_id AS VARCHAR) as location_id, ed.score, ed.studying from education ed WHERE"
                " ed.candidate_id = :candidate_id and ed.institute = :institute and course = :course",
                dict(candidate_id=payload['candidate_id'], institute=payload['institute'], course=payload['course'])
            ).first()
        else:
            results = uow.session.execute(
                "SELECT CAST(ed.id AS VARCHAR) AS id, ed.candidate_id, ed.institute, ed.course, to_char(ed.start_date,"
                " 'YYYY-MM-DD') AS start_date, to_char(ed.end_date, 'YYYY-MM-DD') AS end_date,"
                " CAST(ed.location_id AS VARCHAR) as location_id, ed.score, ed.studying from education ed WHERE"
                " ed.candidate_id = :candidate_id and ed.institute = :institute and course = :course and location_id = :location_id",
                dict(candidate_id=payload['candidate_id'], institute=payload['institute'], course=payload['course'],
                     location_id=payload['location_id'])
            ).first()

        # print(f"==========results=========={results}")
        if results is not None:
            temp = dict(results)
            if temp['location_id'] is not None:
                location = uow.session.execute(
                    "SELECT CONCAT_WS(' | ',city,country) as city FROM location WHERE id = :location_id",
                    dict(location_id=temp['location_id'])
                ).first()
                if location is not None:
                    temp['city'] = location.city
                else:
                    temp['city'] = None
            else:
                temp['city'] = None
            uow.session.close()
            return temp
        else:
            return False


def fetch_specific_work_experience(payload: dict, uow: PathfinderSQLUoW, message: str = ""):
    with uow:
        results = uow.session.execute(
            """
            SELECT CAST(we.id AS VARCHAR) AS id, we.candidate_id, we.title, 
            to_char(we.start_date, 'YYYY-MM-DD') AS start_date, 
            to_char(we.end_date, 'YYYY-MM-DD') AS end_date, we.company, 
            we.employment_type, CAST(we.location AS VARCHAR) AS location_id, 
            we.responsibilities, we.current_working_status, CONCAT_WS(' | ',l.city,l.country) as city
            FROM work_experience we 
            LEFT JOIN
            location l ON l.id = we.location 
            WHERE
            we.candidate_id = :candidate_id AND we.title = :title AND 
            we.company = :company
            """,
            dict(candidate_id=payload['candidate_id'], title=payload['title'], company=payload['company'])
        ).first()
        if results is not None:
            return {"results": dict(results), "message": message}
        else:
            return {"results": {}, "message": "Work Experience Data not found", "code": "404", "success": False}


def get_skills_by_id_type(uow: PathfinderSQLUoW, candidate_id: str, skill_type: str = 'ALL'):
    """
    Fetch skills of requested candidate_id and skill_type. Default -
    It will fetch all skills of candidate i.e including primary and secondary skill_type.

    Parameters:
        uow (PathfinderSQLUoW): Pathfinder sql uow.
        candidate_id (str): Candidate id.
        skill_type (str): Skill Type default 'ALL'. Options - 'ALL', 'primary', 'secondary'.
    Returns:
        List of Skills
    Raises:
        TdpException: If invalid skill_type is provided.
    """

    with uow:
        query = """
        SELECT  
            CAST(id AS VARCHAR) as id, name, skill_type, candidate_id, proficiency, 
            experience_in_years, experience_in_months, last_used_month, last_used_year 
        FROM skill WHERE candidate_id = :candidate_id;
        """
        if skill_type == 'ALL':
            return list(uow.session.execute(query, dict(candidate_id=candidate_id)))
        elif skill_type == 'primary' or skill_type == 'secondary':
            query = """
            SELECT  
                CAST(id AS VARCHAR) as id, name, skill_type, candidate_id, proficiency, 
                experience_in_years, experience_in_months, last_used_month, last_used_year 
            FROM skill WHERE candidate_id = :candidate_id  AND skill_type = :skill_type;
            """
            return list(uow.session.execute(query, dict(candidate_id=candidate_id, skill_type=skill_type)))
        else:
            raise TdpException(TEM.INVALID_SKILL_TYPE, TEC.INVALID_SKILL_TYPE)


def fetch_specific_skill(payload: list, uow: PathfinderSQLUoW):
    skills = []
    with uow:
        if len(payload) > 0:
            candidate_id = payload[0]['candidate_id']
            updated_skills_list = [skill['name'] for skill in payload]
            results = list(uow.session.execute("""
                SELECT CAST(id AS VARCHAR) as id, name, skill_type, candidate_id, proficiency, experience_in_years,
                experience_in_months, last_used_month, last_used_year FROM skill WHERE candidate_id = :candidate_id
                AND name IN :skill_name""", dict(candidate_id=candidate_id, skill_name=tuple(updated_skills_list))))
            skills = [dict(skill) for skill in results]

    return skills


def fetch_specific_certification(payload: dict, minio_obj, uow: PathfinderSQLUoW):
    result = None
    with uow:
        query = """
            SELECT CAST(id AS VARCHAR) AS id, title, certificate_id, candidate_id, TO_CHAR(valid_from, 'YYYY-MM-DD')
            AS valid_from, TO_CHAR(valid_to, 'YYYY-MM-DD') AS valid_to, image_url, certificate_url, issued_by,
            expires, skills, file_name 
            FROM certificate 
            WHERE candidate_id = :candidate_id AND title = :title AND issued_by = :issued_by
        """
        query_dict = dict(candidate_id=payload['candidate_id'], title = payload['title'], issued_by = payload['issued_by'])
        if payload['certificate_id']:
            query+= " AND certificate_id = :certificate_id;"
            query_dict.update(certificate_id=payload['certificate_id'])
        results = uow.session.execute(query, query_dict).first()
        if not results:
            return {}
            #raise TdpException(TEM.CERTIFICATE_UPDATE_FAILED_SQL, TEC.CERTIFICATE_UPDATE_FAILED_SQL)
        result = dict(results)
        try:
            file_url_object = minio_obj.fetch(None, result['image_url'], generate_url=True, minutes=5)
            if file_url_object['success']:
                result['image_url'] = file_url_object['data']
            else:
                result['image_url'] = None
        except:
            result['image_url'] = None
        return result


def fetch_specific_visa(payload: dict, uow: PathfinderSQLUoW):
    with uow:
        results = uow.session.execute(
            "SELECT CAST(id AS VARCHAR) AS id, candidate_id, visa_type, country, to_char(valid_from, 'YYYY-MM-DD')"
            " AS valid_from, to_char(valid_till, 'YYYY-MM-DD') AS valid_till from visa_details WHERE"
            " candidate_id = :candidate_id and visa_type = :visa_type and country = :country",
            dict(
                candidate_id=payload['candidate_id'],
                visa_type=payload['visa_type'],
                country=payload['country']
            )
        ).first()
        uow.session.close()
        if results is not None:
            result = dict(results)
            return result
        else:
            return False


def fetch_specific_candidate_project(project_id: str, uow: PathfinderSQLUoW):
    with uow:
        result = uow.session.execute(
            "SELECT CAST(pc.id AS VARCHAR) AS id, pc.candidate_id, pc.project_id, pc.project_name,"
            " to_char(pc.assignment_start_date, 'YYYY-MM-DD')"
            " AS assignment_start_date, to_char(pc.assignment_end_date, 'YYYY-MM-DD') AS assignment_end_date,"
            " pc.is_current_employee, pc.skills, pc.role_id, pc.responsibilities,"
            " CAST(pc.account_id AS VARCHAR) as account_id, pc.members FROM"
            " project_candidate pc WHERE pc.id = :project_id",
            dict(project_id=project_id)
        ).first()
        uow.session.close()
        if result is not None:
            project_data = dict(result)
            fetch_account_name = uow.session.execute(
                "SELECT account_name FROM account WHERE id = :account_id",
                dict(account_id=project_data['account_id'])
            ).first()
            if fetch_account_name is not None:
                project_data['account_name'] = fetch_account_name.account_name
            else:
                project_data['account_name'] = None
            return project_data
        else:
            return False


def job_feedback_exists(payload: dict, uow: PathfinderSQLUoW):
    """
    Verify if job feedback exists for requested candidate_id and job_id.

    Parameters:
        payload (dict): This is a request object.
        uow (PathfinderSQLUoW): Pathfinder sql uow.
    Returns:
        True if job feedback exists else False.
    Raises:
        None
    """
    with uow:
        job_feedback = list(uow.session.execute(
            'SELECT preferred FROM job_feedback WHERE job_id = :job_id AND candidate_id = :candidate_id',
            dict(job_id=payload['job_id'], candidate_id=payload['candidate_id'])
        ))
        return True if len(job_feedback) > 0 else False


def job_search(payload: dict, elastic: ElasticUoW, ds_services: DSController, uow: PathfinderSQLUoW,
               rules_services: RulesController, tenant_id):
    check_profile_completion = get_profile_completion_by_candidate_id(payload['candidate_id'], uow)
    with uow:
        if (payload['query'] is None or payload['query'] == '' or isinstance(payload['query'], str) is False) \
                and (payload['location'] is None or payload['location'] == '' or payload['location'] is False):
            return {'response': False, 'message': 'Please provide a valid search string'}
        check_applied_jobs = list(uow.session.execute(
            "SELECT job_id FROM applications WHERE candidate_id = :candidate_id AND application_status = 'applied'",
            dict(candidate_id=payload['candidate_id'])
        ))

        applied_jobs = []
        if len(check_applied_jobs) > 0:
            applied_jobs = [job.job_id for job in check_applied_jobs]

        fetch_bookmark = list(uow.session.execute(
            "SELECT CAST(id AS VARCHAR) AS bookmark_id, job_id from bookmark where candidate_id = :candidate_id",
            dict(candidate_id=payload['candidate_id'])
        ))

        check_interested_jobs = list(uow.session.execute(
            "SELECT job_id FROM express_interest WHERE candidate_id = :candidate_id",
            dict(candidate_id=payload['candidate_id'])
        ))

        interested_jobs = []
        if len(check_interested_jobs) > 0:
            interested_jobs = [int_job.job_id for int_job in check_interested_jobs]

        bookmarked_jobs = {}
        if len(fetch_bookmark) > 0:
            for bookmark in fetch_bookmark:
                bookmarked_jobs[str(bookmark[1])] = {'bookmarked': True, 'bookmark_id': bookmark[0]}

        skills_list = []
        fetch_candidate_skills = list(uow.session.execute(
            "SELECT name FROM skill WHERE candidate_id = :candidate_id",
            dict(candidate_id=payload['candidate_id'])
        ))
        if len(fetch_candidate_skills) > 0:
            for skill in fetch_candidate_skills:
                skills_list.append(skill.name)

        # Preferences Fetch
        role_list = []
        grade_list = []
        location_list = []
        skills_pref_list = []
        account_list = []
        manager_list = []
        if check_profile_completion['unlock_smart_jobs']:
            fetch_preferences = uow.session.execute(
                "SELECT CAST(id AS VARCHAR) AS preferences_id FROM preferences WHERE candidate_id = :candidate_id",
                dict(candidate_id=payload['candidate_id'])
            ).first()
            if fetch_preferences is not None:
                fetch_role_preference = list(uow.session.execute(
                    "SELECT CAST(role_id AS VARCHAR) AS role_id FROM role_preferences WHERE preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))
                if len(fetch_role_preference) > 0:
                    for role in fetch_role_preference:
                        role_list.append(role.role_id)

                fetch_grade_preference = list(uow.session.execute(
                    "SELECT CAST(grade_id AS VARCHAR) AS grade_id FROM grade_preferences WHERE"
                    " preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))
                if len(fetch_grade_preference) > 0:
                    for grade in fetch_grade_preference:
                        grade_list.append(grade.grade_id)

                fetch_location_preference = list(uow.session.execute(
                    "SELECT CAST(location_id AS VARCHAR) AS location_id FROM location_preferences WHERE"
                    " preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))
                if len(fetch_location_preference) > 0:
                    for location in fetch_location_preference:
                        location_list.append(location.location_id)

                fetch_skill_preference = list(uow.session.execute(
                    "SELECT skill_name FROM skill_preferences WHERE preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))
                if len(fetch_skill_preference) > 0:
                    for skill in fetch_skill_preference:
                        skills_pref_list.append(skill.skill_name)

                fetch_account_preference = list(uow.session.execute(
                    "SELECT CAST(account_id AS VARCHAR) AS account_id FROM account_preferences"
                    " WHERE preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))

                if len(fetch_account_preference) > 0:
                    for account in fetch_account_preference:
                        account_list.append(account.account_id)

                fetch_manager_preference = list(uow.session.execute(
                    "SELECT CAST(manager_id AS VARCHAR) AS manager_id FROM manager_preferences"
                    " WHERE preferences_id = :pref_id",
                    dict(pref_id=fetch_preferences.preferences_id)
                ))

                if len(fetch_manager_preference) > 0:
                    for manager in fetch_manager_preference:
                        manager_list.append(manager.manager_id)

        q = Dict()
        q.query.bool.must = []
        q.query.bool.should = []

        query_function = lambda query, operator: {'simple_query_string': {'query': query,
                                                                          'fields': ['project_details.skills', 'title',
                                                                                     'primary_skills',
                                                                                     'secondary_skills'],
                                                                          'default_operator': operator}}

        if "and" in payload['query'].lower().split():
            input_query = payload['query'].lower().split()
            query_list = [i for i in input_query if i != "and"]
            q.query.bool.must = [query_function(query, "and") for query in query_list if
                                 "and" in input_query and query is not [] and query is not None and query != '']

        elif "or" in payload['query'].lower().split():
            input_query = payload['query'].lower().split()
            query_list = [i for i in input_query if i != "or"]
            q.query.bool.should = [query_function(query, "or") for query in query_list if
                                   "or" in input_query and query is not [] and query is not None and query != '']

        elif "not" in payload['query'].lower().split():
            input_query = payload['query'].lower().split()
            query_list = input_query[:input_query.index('not')]
            q.query.bool.must = [query_function(query, "and") for query in query_list if
                                 query is not [] and query is not None and query != '']
        else:
            query = payload['query']
            if query is not [] and query is not None and query != '':
                q.query.bool.must.append(query_function(query, "and"))
        if payload['location'] is not [] and payload['location'] is not None and payload['location'] != '':
            location = payload['location'].split('|')
            loc_q_string = Dict()
            loc_q_string.query_string.query = ' AND '.join(location)

            loc_q_string.query_string.fields = ['location.city', 'location.country', 'location.state']
            q.query.bool.must.append(loc_q_string)

        if len(applied_jobs) > 0:
            ids_query = {'ids': {'values': applied_jobs}}
            q.query.bool.must_not = []
            q.query.bool.must_not.append(ids_query)
        q['from'] = 0
        q['size'] = 10
        complete_job_results = []
        # rollbar.report_message(json.dumps(q.to_dict()))
        if len(q.query.bool.must) or len(q.query.bool.should) > 0:
            with elastic:
                results = elastic.elastic_repo.job_search(
                    q.to_dict(),
                    [
                        'job_id',
                        'title',
                        'apply_by',
                        'posted_date',
                        'location',
                        'account.account_name',
                        'project_details.name',
                        'open_positions',
                        'start_date',
                        'experience_lower',
                        'grade.grade_code',
                        'hot_job',
                        'role_id',
                        'grade_id',
                        'location_id',
                        'account_id',
                        'primary_skills',
                        'secondary_skills',
                        'resource_manager_id'
                    ]
                )

                job_recommendations = {}
                jobs_list_for_recommendations = [job['_source']['job_id'] for job in results['hits']['hits']]
                rules_engine_job_response_list = rules_services.get_filtered_jobs_list_for_recommendation(
                    jobs_list_for_recommendations,
                    candidate_id=payload['candidate_id'],
                    results_size=len(jobs_list_for_recommendations),
                    source_fields=[],
                    tenant_id=tenant_id
                )
                if isinstance(rules_engine_job_response_list, dict) and rules_engine_job_response_list[
                    'response'] is False:
                    return {'response': False, 'message': 'Rules Application Failure'}
                rules_engine_job_response_dict = {}
                for job in rules_engine_job_response_list['results']:
                    if job['can_apply'] is True:
                        rules_engine_job_response_dict[job['job_id']] = {'can_apply': job['can_apply']
                            , 'messages': job['messages']}
                    else:
                        rules_engine_job_response_dict[job['job_id']] = {'can_apply': job['can_apply'],
                                                                         'express_interest': job['express_interest']
                            , 'messages': job['messages']}

                jobs_ids_list_after_rules = manage_job_id_tenant_specific_for_ds(
                                            rules_engine_job_response_list['results'])
                recommendations = ds_services.fetch_job_recommendations(
                    payload['candidate_id'],
                    jobs_ids_list_after_rules
                )
                if recommendations['response'] and recommendations.get('results', False) is not False \
                        and len(recommendations['results']) > 0:
                    # rollbar.report_message('Recommendations Count: ' + str(len(recommendations['results'])))
                    recommendations['results'] = manage_job_id_tenant_specific_for_ds(recommendations['results'], True)
                    for recommendation in recommendations['results']:
                        job_recommendations[recommendation['job_id']] = recommendation['rank']

                today = datetime.date(datetime.today())
                for jb in results['hits']['hits']:
                    job = jb['_source']
                    if "account" not in job.keys():
                        job['account'] = {"account_name":None}
                    if "project_details" not in job.keys():
                        job['project_details'] = {'name':None}
                    if "grade_id" not in job.keys():
                        job['grade_id']=None
                        job['grade'] = {"grade_code":None,"grade_level":None}
                    if job_recommendations.get(job['job_id'], False) is not False:
                        temp = {
                            'job_id': job['job_id'],
                            'card_details': {
                                'job_title': job['title'],
                                'apply_by': job['apply_by'],
                                'posted_date': job['posted_date'],
                                'city': job['location']['city'],
                                'country': job['location']['country'],
                                'account_name': job['account']['account_name'],
                                'project_name': job['project_details']['name'],
                                'open_positions': job['open_positions'],
                                'start_date': job['start_date'],
                                'experience_lower': job['experience_lower'],
                                'grade_code': job['grade']['grade_code'],
                                'hot_job': job['hot_job'],
                                'grade_id': job['grade_id'],
                                'role_id': job['role_id'],
                                'location_id': job['location_id'],
                                'account_id': job['account_id'],
                                'resource_manager_id': job['resource_manager_id'],
                                'primary_skills': job['primary_skills'],
                                'secondary_skills': job['secondary_skills']
                            },
                            'job_feedback': {
                                'action_performed': False,
                                'preferred': False
                            },
                            'smart_jobs_features': {}
                        }
                        temp['messages'] = rules_engine_job_response_dict[job['job_id']]['messages']
                        temp['can_apply'] = rules_engine_job_response_dict[job['job_id']]['can_apply']

                        if rules_engine_job_response_dict[job['job_id']].get('express_interest', False) is not False:
                            temp['express_interest'] = rules_engine_job_response_dict[job['job_id']]['express_interest']

                        job_feedback = uow.session.execute(
                            'SELECT preferred FROM job_feedback WHERE job_id = :job_id AND candidate_id = :candidate_id',
                            dict(job_id=job['job_id'], candidate_id=payload['candidate_id'])
                        ).first()
                        if job_feedback is not None:
                            temp['job_feedback']['action_performed'] = True
                            # if feedback is negative, then it will be removed from recommendations list
                            if job_feedback.preferred:
                                temp['job_feedback']['preferred'] = job_feedback.preferred
                            else:
                                continue

                        applicants = uow.session.execute(
                            "SELECT count(job_id) AS applicants_count FROM applications WHERE job_id = :job_id",
                            dict(job_id=job['job_id'])
                        ).first()
                        if applicants is None:
                            temp['card_details']['applicants_count'] = 0
                        else:
                            temp['card_details']['applicants_count'] = applicants.applicants_count
                        if job['job_id'] in applied_jobs:
                            temp['status'] = 'applied'
                        elif job['job_id'] in interested_jobs:
                            temp['status'] = 'interested'
                        else:
                            temp['status'] = 'available'

                        if bookmarked_jobs.get(job['job_id'], False) is False:
                            temp['card_details']['bookmarked'] = False
                            temp['card_details']['bookmark_id'] = None
                        else:
                            temp['card_details']['bookmarked'] = bookmarked_jobs[str(job['job_id'])]['bookmarked']
                            temp['card_details']['bookmark_id'] = bookmarked_jobs[str(job['job_id'])]['bookmark_id']
                        try:
                            posted_date = datetime.strptime(temp['card_details']['posted_date'], '%Y-%m-%d').date()
                            delta_days = today - posted_date
                        except:
                            delta_days = 0
                        temp['card_details']['posted_days'] = str(delta_days.days) + ' Days Ago'
                        apply_by_days = datetime.strptime(temp['card_details']['apply_by'], '%Y-%m-%d').date() - today
                        temp['card_details']['days_left'] = apply_by_days.days
                        if apply_by_days.days <= 0:
                            temp['card_details']['days_left'] = 0
                        temp['card_details']['posted_date'] = posted_date.__format__('%d-%b-%Y')
                        del temp['card_details']['apply_by']
                        temp['smart_jobs_features'] = {}
                        if check_profile_completion['unlock_smart_jobs']:
                            preference_match_count = 0
                            preferences_match = {
                                'role_preferences': False,
                                'grade_preferences': False,
                                'location_preferences': False,
                                'skill_preferences': False,
                                'account_preferences': False,
                                'manager_preferences': False
                            }
                            if job['role_id'] in role_list:
                                preferences_match['role_preferences'] = True
                                preference_match_count += 1
                            if job['grade_id'] in grade_list:
                                preferences_match['grade_preferences'] = True
                                preference_match_count += 1
                            if job['location_id'] in location_list:
                                preferences_match['location_preferences'] = True
                                preference_match_count += 1
                            if job['primary_skills'] in skills_pref_list:
                                preferences_match['skill_preferences'] = True
                                preference_match_count += 1
                            if job['account_id'] in account_list:
                                preferences_match['account_preferences'] = True
                                preference_match_count += 1
                            if job['resource_manager_id'] in manager_list:
                                preferences_match['manager_preferences'] = True
                                preference_match_count += 1

                            if job['primary_skills'] is None:
                                primary_skills = []
                            else:
                                primary_skills = job['primary_skills']
                            if job['secondary_skills'] is None:
                                secondary_skills = []
                            else:
                                secondary_skills = job['secondary_skills']
                            combined_skills_list = skills_list + list(set(primary_skills + secondary_skills))
                            counter = Counter(combined_skills_list)
                            matched_count = 0
                            for key, value in counter.items():
                                if value > 1:
                                    matched_count += 1
                            temp['smart_jobs_features']['count_of_matching_skills'] = matched_count
                            temp['smart_jobs_features']['hot_job'] = temp['card_details']['hot_job']
                            if len(job_recommendations.values()) > 0:
                                temp['smart_jobs_features']['rank'] = job_recommendations[temp['job_id']]
                                job_skills = primary_skills + secondary_skills
                                job_skills = set(job_skills)
                                match_percent = (matched_count / len(job_skills)) * 100
                                temp['smart_jobs_features']['match_percent'] = match_percent
                                if job_recommendations[job['job_id']] <= 20 and preference_match_count >= 2 \
                                        and match_percent >= 60:
                                    temp['smart_jobs_features']['match'] = 'Strong Match'
                                elif job_recommendations[temp['job_id']] <= 20 and \
                                        (preference_match_count > 0 and preference_match_count < 2) \
                                        and match_percent >= 60:
                                    temp['smart_jobs_features']['match'] = 'Good Match'
                                else:
                                    temp['smart_jobs_features']['rank'] = 0
                                    temp['smart_jobs_features']['match_percent'] = 0
                                    temp['smart_jobs_features']['match'] = None
                            else:
                                temp['smart_jobs_features']['rank'] = 0
                                temp['smart_jobs_features']['match_percent'] = 0
                                temp['smart_jobs_features']['match'] = None
                            if delta_days.days < 15:
                                temp['smart_jobs_features']['new_job'] = True
                            else:
                                temp['smart_jobs_features']['new_job'] = False
                            temp['smart_jobs_features']['preferences_match'] = preferences_match
                            del temp['card_details']['hot_job']
                            del temp['card_details']['primary_skills']
                            del temp['card_details']['secondary_skills']
                            del temp['card_details']['grade_id']
                            del temp['card_details']['role_id']
                            del temp['card_details']['location_id']
                            del temp['card_details']['account_id']
                            del temp['card_details']['resource_manager_id']
                        complete_job_results.append(temp)
            if len(complete_job_results) > 0:
                return {
                    'response': True,
                    'smart_jobs': check_profile_completion['unlock_smart_jobs'],
                    'total_results_count': len(complete_job_results),
                    'results': complete_job_results
                }
            else:
                return {'response': False, 'message': 'No Results Found'}
        else:
            return {'response': False, 'message': 'No Results Found'}


def prepare_project_job_data_for_write(payload: dict, uow: PathfinderSQLUoW):
    with uow:
        return_payload = dict()
        return_payload['project_id'] = payload['project_id']
        return_payload['name'] = payload['name']
        return_payload['status'] = payload['status']
        return_payload['start_date'] = payload['start_date']
        return_payload['end_date'] = payload['end_date']

        return_payload['short_name'] = None
        if payload.get('short_name', False) is not False:
            return_payload['short_name'] = payload['short_name']

        return_payload['account_id'] = None
        if payload.get('account_id', False) is not False:
            account = uow.session.execute(
                "SELECT CAST(id AS VARCHAR) AS account_id FROM account WHERE account_id = :account_id",
                dict(account_id=payload['account_id'])
            ).first()
            if account is not None:
                return_payload['account_id'] = account.account_id

        return_payload['cost_center'] = None
        if payload.get('cost_center', False) is not False:
            return_payload['cost_center'] = payload['cost_center']

        return_payload['effective_date'] = None
        if payload.get('effective_date', False) is not False:
            return_payload['effective_date'] = payload['effective_date']

        return_payload['description'] = None
        if payload.get('description', False) is not False:
            return_payload['description'] = payload['description']

        return_payload['subsidiary_id'] = None
        if payload.get('subsidiary_id', False) is not False:
            subsidiary = uow.session.execute(
                "SELECT CAST(id AS VARCHAR) AS subsidiary_id FROM subsidiary WHERE subsidiary_id = :subsidiary_id",
                dict(subsidiary_id=payload['subsidiary_id'])
            ).first()
            if subsidiary is not None:
                return_payload['subsidiary_id'] = subsidiary.subsidiary_id

        return_payload['skills'] = []
        if payload.get('skills', False) is not False:
            return_payload['skills'] = payload['skills']

        return return_payload


def prepare_new_candidate_ingestion_data(payload: dict, uow: PathfinderSQLUoW):
    with uow:
        return_payload = dict()
        return_payload['candidate_id'] = payload['candidate_id'].strip()
        return_payload['new_user'] = True
        return_payload['first_name'] = payload['first_name'].strip()
        return_payload['last_name'] = payload['last_name'].strip()
        return_payload['email'] = payload['email']
        return_payload['title'] = payload['title']
        return_payload['date_of_joining'] = None
        return_payload['employment_type'] = payload['employment_type']
        return_payload['total_exp'] = payload['total_exp']
        return_payload['line_manager_id'] = payload['line_manager_id']
        return_payload['tenant_id'] = payload['tenant_id'].strip()
        return_payload['client_id'] = payload['client_id'].strip()
        return_payload['sub_grade_id'] = None
        return_payload['grade_id'] = None
        return_payload['role_id'] = None
        return_payload['location_id'] = None
        return_payload['subsidiary_id'] = None
        return_payload['function'] = None
        return_payload['picture_url'] = None
        return_payload['resume_url'] = None
        return_payload['linkedin'] = None
        return_payload['twitter'] = None
        return_payload['stackoverflow'] = None
        return_payload['github'] = None
        return_payload['resume_ext'] = None
        return_payload['applying_jobs'] = False

        if payload['email'] is None or payload['email'].strip() == "":
            return_payload['email'] = payload['candidate_id'].strip() + "@noemail.com"

        if payload['date_of_joining'].strip():
            return_payload['date_of_joining'] = payload['date_of_joining'].strip()

        if 'sub_grade' in payload and payload['sub_grade'].strip():
            fetch_sub_grade = EntityService.get_sub_grade_by_sub_grade_code(payload['sub_grade'], uow)
            if fetch_sub_grade is not None:
                return_payload['sub_grade_id'] = fetch_sub_grade.sub_grade_id
            else:
                return False, "Invalid Sub-grade"

        grade = EntityService.get_grade_by_grade_code(payload['grade_id'], uow)
        if grade is not None:
            return_payload['grade_id'] = grade.grade_id
        else:
            return False, "Invalid Grade"

        role = EntityService.get_role_by_role_id_code(payload['role_id'], uow)
        if role is not None:
            return_payload['role_id'] = role.role_id
        else:
            return False, "Invalid Role"

        location = EntityService.get_location_by_city_country(payload['city'], payload['country'], uow)
        if location is not None:
            return_payload['location_id'] = location.location_id
        else:
            return False, "Invalid Location"

        if 'function' in payload and payload['function'] is not None and payload['function'].strip() != "":
            fetch_function = EntityService.get_function_by_short_name(payload['function'], uow)
            if fetch_function is not None:
                return_payload['function'] = fetch_function.function_id
            else:
                fetch_function = EntityService.get_function_by_function_name(payload['function'], uow)
                if fetch_function is not None:
                    return_payload['function'] = fetch_function.function_id
                else:
                    return False, "Invalid Function"

        return return_payload, None


def prepare_existing_candidate_ingestion_data(payload: dict, candidate, uow: PathfinderSQLUoW):
    with uow:
        return_payload = dict()
        return_payload['candidate_id'] = payload['candidate_id'].strip()
        return_payload['first_name'] = payload['first_name'].strip()
        return_payload['last_name'] = payload['last_name'].strip()
        return_payload['new_user'] = candidate.new_user
        return_payload['email'] = candidate.email
        return_payload['title'] = candidate.title
        return_payload['date_of_joining'] = candidate.date_of_joining
        return_payload['employment_type'] = candidate.employment_type
        return_payload['total_exp'] = candidate.total_exp
        return_payload['line_manager_id'] = candidate.line_manager_id
        return_payload['sub_grade_id'] = candidate.sub_grade_id
        return_payload['grade_id'] = candidate.grade_id
        return_payload['role_id'] = candidate.role_id
        return_payload['location_id'] = candidate.location_id
        return_payload['subsidiary_id'] = candidate.subsidiary_id
        return_payload['function'] = candidate.function
        return_payload['picture_url'] = candidate.picture_url
        return_payload['resume_url'] = candidate.resume_url
        return_payload['linkedin'] = candidate.linkedin
        return_payload['twitter'] = candidate.twitter
        return_payload['stackoverflow'] = candidate.stackoverflow
        return_payload['github'] = candidate.github
        return_payload['resume_ext'] = candidate.resume_ext
        return_payload['applying_jobs'] = candidate.applying_jobs
        return_payload['walkthrough_required'] = candidate.walkthrough_required
        return_payload['resume_size'] = candidate.resume_size
        return_payload['resume_uploaded_name'] = candidate.resume_uploaded_name
        return_payload['resume_uploaded_date'] = candidate.resume_uploaded_date

        if payload['email'] is not None and payload['email'].strip() != "":
            return_payload['email'] = payload['email'].strip()

        if payload['title'] is not None and payload['title'].strip() != "":
            return_payload['title'] = payload['title'].strip()

        if payload['date_of_joining'] is not None and payload['date_of_joining'].strip() != "":
            return_payload['date_of_joining'] = payload['date_of_joining'].strip()

        if payload['employment_type'] is not None and payload['employment_type'].strip() != "":
            return_payload['employment_type'] = payload['employment_type'].strip()

        if payload['total_exp'] is not None and int(payload['total_exp']) > 0:
            return_payload['total_exp'] = payload['total_exp']

        if payload['line_manager_id'] is not None and payload['line_manager_id'].strip() != "":
            return_payload['line_manager_id'] = payload['line_manager_id'].strip()

        if 'sub_grade' in payload and payload['sub_grade'] is not None and payload['sub_grade'].strip() != "":
            fetch_sub_grade = EntityService.get_sub_grade_by_sub_grade_code(payload['sub_grade'], uow)
            if fetch_sub_grade is not None:
                return_payload['sub_grade_id'] = fetch_sub_grade.sub_grade_id
            else:
                return False, "Invalid Sub-grade"

        #if payload['grade_id'] is not None and payload['grade_id'].strip() != "":
        grade = EntityService.get_grade_by_grade_code(payload['grade_id'], uow)
        if grade is not None:
            return_payload['grade_id'] = grade.grade_id
        else:
            return False, "Invalid Grade"

        #if payload['role_id'] is not None and payload['role_id'].strip() != "":
        role = EntityService.get_role_by_role_id_code(payload['role_id'], uow)
        if role is not None:
            return_payload['role_id'] = role.role_id
        else:
            return False, "Invalid Role"

        #if payload['city'] is not None and payload['city'].strip() != "":
        location = EntityService.get_location_by_city_country(payload['city'], payload['country'], uow)
        if location is not None:
            return_payload['location_id'] = location.location_id
        else:
            return False, "Invalid Location"

        if 'function' in payload and payload['function'] is not None and payload['function'].strip() != "":
            fetch_function = EntityService.get_function_by_short_name(payload['function'], uow)
            if fetch_function is not None:
                return_payload['function'] = fetch_function.function_id
            else:
                fetch_function = EntityService.get_function_by_function_name(payload['function'], uow)
                if fetch_function is not None:
                    return_payload['function'] = fetch_function.function_id
                else:
                    return False, "Invalid Function"

        return return_payload, None


def prepare_candidate_ingestion_data(payload: dict, uow: PathfinderSQLUoW):
    candidate_exists, candidate = EntityService.get_candidate_data_by_candidate_id(payload['candidate_id'], uow)
    if not candidate_exists:
        return_payload, error = prepare_new_candidate_ingestion_data(payload, uow)
    else:
        return_payload, error = prepare_existing_candidate_ingestion_data(payload, candidate, uow)
    return return_payload, candidate_exists, error


def upsert_candidate_in_ds_elastic(payload: dict, tenant_id: str, queue_conn: QueueUoW, uow: PathfinderSQLUoW, elastic: ElasticUoW):
    """
    Method to ingest candidate data into DS elastic via queue
    """
    role_name = None
    grade_code = None
    with uow:
        role = EntityService.get_role_by_role_id_code(payload['role_id'], uow)
        if role is not None:
            role_name = role.role_name
        grade = EntityService.get_grade_by_grade_code(payload['grade_id'], uow)
        if grade is not None:
            grade_code = grade.grade_code
    with elastic:
        try:
            analysis_payload = dict()
            analysis_payload['TENANT-ID'] = tenant_id
            analysis_payload['id'] = payload['candidate_id']
            analysis_payload['client_id'] = tenant_id
            analysis_payload['internal_role'] = role_name
            analysis_payload['grade'] = grade_code
            analysis_payload['manually_created'] = False
            analysis_payload['summary'] = ""
            analysis_payload['experience'] = payload['total_exp']
            analysis_payload['resume_text'] = ""
            with queue_conn:
                analysis_payload['TENANT-ID'] = tenant_id
                queue_conn.queue_repo.publish_supply_analysis_task(analysis_payload)
        except Exception as e:
            print("Unable to upsert candidate in DS elastic!")
            print(e)


def prepare_candidate_data(payload: dict, uow: PathfinderSQLUoW):
    with uow:
        return_payload = dict()
        return_payload['candidate_id'] = payload['candidate_id']
        return_payload['first_name'] = payload['first_name']
        return_payload['last_name'] = payload['last_name']
        return_payload['email'] = payload['email']
        return_payload['title'] = payload['title']
        return_payload['date_of_joining'] = payload['date_of_joining']
        return_payload['employment_type'] = payload['employment_type']
        return_payload['applying_jobs'] = True
        return_payload['total_exp'] = payload['total_exp']
        return_payload['line_manager_id'] = payload['line_manager_id']
        return_payload['tenant_id'] = payload['tenant_id']
        return_payload['client_id'] = payload['client_id']
        #return_payload['role_id'] = None
        #return_payload['grade_id'] = None
        return_payload['sub_grade_id'] = None
        return_payload['subsidiary_id'] = None
        return_payload['function'] = None
        return_payload['picture_url'] = None
        return_payload['resume_url'] = None
        return_payload['linkedin'] = None
        return_payload['twitter'] = None
        return_payload['stackoverflow'] = None
        return_payload['github'] = None
        return_payload['resume_ext'] = None
        ##return_payload['walkthrough_required'] = True
        return_payload['new_user'] = False

        check_candidate = EntityService.get_candidate_count_by_candidate_id(payload['candidate_id'], uow)
        if check_candidate is None or check_candidate.cand_count == 0:
            return_payload['new_user'] = True

        if 'sub_grade_id' in payload and payload['sub_grade_id'] is not None:
            fetch_sub_grade = EntityService.get_sub_grade_by_sub_grade_code(payload['sub_grade'], uow)
            if fetch_sub_grade is not None:
                return_payload['sub_grade_id'] = fetch_sub_grade.sub_grade_id
            else:
                return False, "Invalid Sub-grade"

        fetch_grade = EntityService.get_grade_by_grade_code(payload['grade_id'], uow)
        if fetch_grade is not None:
            return_payload['grade_id'] = fetch_grade.grade_id
        else:
            return False, "Invalid Grade"

        fetch_role = None
        fetch_role = EntityService.get_role_by_role_id_code(payload['role_id'], uow)
        if fetch_role is not None:
            return_payload['role_id'] = fetch_role.role_id
        else:
            return False, "Invalid Role"

        fetch_location = EntityService.get_location_by_city_country(payload['city'], payload['country'], uow)
        if fetch_location is not None:
            return_payload['location_id'] = fetch_location.location_id
        else:
            return False, "Invalid location"

        if payload['function'] is not None and payload['function'].strip() != "":
            fetch_function = EntityService.get_function_by_short_name(payload['function'], uow)
            if fetch_function is not None:
                return_payload['function'] = fetch_function.function_id
            else:
                fetch_function = EntityService.get_function_by_function_name(payload['function'], uow)
                if fetch_function is not None:
                    return_payload['function'] = fetch_function.function_id
                else:
                    return False, "Invalid Function"
        elif fetch_role is not None:
            job_family = EntityService.get_job_family_by_job_family_id_code(payload['function'], uow)
            if job_family is not None:
                return_payload['function'] = fetch_role.job_family_id
            else:
                return False, "Invalid Function"

        return return_payload, None

def prepare_job_data(payload: dict, uow: PathfinderSQLUoW, tenant_id: None):
    with uow:
        return_payload = dict()
        return_payload['job_id'] = payload['job_id']
        return_payload['title'] = payload['title']
        return_payload['posted_date'] = payload['posted_date']
        return_payload['open_positions'] = payload['open_positions']
        return_payload['hot_job'] = False
        if payload['hot_job'] is not None and payload['hot_job'].lower() == 'true':
            return_payload['hot_job'] = True
        return_payload['education_qualification'] = payload['education_qualification']
        return_payload['external_job_code'] = payload['external_job_code']
        return_payload['experience_lower'] = payload['experience_lower']
        return_payload['experience_upper'] = payload['experience_upper']
        return_payload['position_start_date'] = payload['position_start_date']
        return_payload['apply_by'] = payload['apply_by']
        return_payload['job_description'] = payload['job_description']
        return_payload['start_date'] = payload['start_date']
        return_payload['end_date'] = payload['end_date']
        return_payload['demand_status'] = payload['demand_status'].lower()
        return_payload['primary_skills'] = payload['primary_skills']
        return_payload['secondary_skills'] = payload['secondary_skills']
        return_payload['additional_skills'] = payload['additional_skills']
        return_payload['shift'] = payload['shift']
        return_payload['sub_grade_id'] = None
        return_payload['hiring_manager_id'] = None
        return_payload['resource_manager_id'] = None
        return_payload['location_id'] = None
        return_payload['account_id'] = None
        return_payload['function_id'] = None
        return_payload['bu_id'] = None
        return_payload['domain_id'] = None
        return_payload['practice_id'] = None
        return_payload['department_id'] = None
        return_payload['role_id'] = None

        # if payload['job_flag'] is not None and payload['job_flag'] == False:
        #     return_payload['job_flag'] = False  # by-default it is True

        if 'hiring_manager_id' in payload:
            if payload['hiring_manager_id'] is not None and payload['hiring_manager_id'].strip() != "":
                return_payload['hiring_manager_id'] = payload['hiring_manager_id']

        if 'resource_manager_id' in payload:
            if payload['resource_manager_id'] is not None and payload['resource_manager_id'].strip() != "":
                return_payload['resource_manager_id'] = payload['resource_manager_id']
            if tenant_id == 'pathfinder-virtusa':
                return_payload['resource_manager_id'] = None
        ##if ('city' in payload and payload['city'] is not None) or ('country' in payload and payload['country'] is not None):
        fetch_location = EntityService.get_location_by_city_country(payload.get('city'), payload.get('country'), uow)
        if fetch_location is not None:
            return_payload['location_id'] = fetch_location.location_id
        else:
            return False, "Invalid Location"

        if 'account_id' in payload and payload['account_id'].strip():
            fetch_account = EntityService.get_account_by_account_id_code(payload['account_id'], uow)
            if fetch_account is not None:
                return_payload['account_id'] = fetch_account.account_id
            else:
                return False, "Invalid Account"

        fetch_grade = EntityService.get_grade_by_grade_code(payload['grade_id'], uow)
        if fetch_grade is not None:
            return_payload['grade_id'] = fetch_grade.grade_id
        else:
            return False, "Invalid Grade"

        if 'sub_grade' in payload and payload['sub_grade'].strip():
            fetch_sub_grade = EntityService.get_sub_grade_by_sub_grade_code(payload['sub_grade'], uow)
            if fetch_sub_grade is not None:
                return_payload['sub_grade_id'] = fetch_sub_grade.sub_grade_id
            else:
                return False, "Invalid Sub-grade"

        fetch_project = EntityService.get_job_project_by_project_id_code(payload['project_id'], uow)
        if fetch_project is not None:
            return_payload['project_id'] = fetch_project.id
        else:
            return False, "Invalid Project"

        fetch_role = None
        if 'role_id' in payload and payload['role_id'].strip():
            fetch_role = EntityService.get_role_by_role_id_code(payload['role_id'], uow)
            if fetch_role is not None:
                return_payload['role_id'] = fetch_role.role_id
            else:
                return False, "Invalid Role"

        if 'function_id' in payload and payload['function_id'].strip():
            fetch_function = EntityService.get_function_by_short_name(payload['function_id'], uow)
            if fetch_function is not None:
                return_payload['function_id'] = fetch_function.function_id
            else:
                fetch_function = EntityService.get_function_by_function_name(payload['function_id'], uow)
                if fetch_function is not None:
                    return_payload['function_id'] = fetch_function.function_id
                else:
                    return False, "Invalid Function"
        elif fetch_role is not None:
            job_family = EntityService.get_job_family_by_job_family_id_code(payload['function_id'], uow)
            if job_family is not None:
                return_payload['function_id'] = fetch_role.job_family_id

        if 'bu_id' in payload and payload['bu_id'].strip():
            business_unit = EntityService.get_business_unit_by_short_name(payload['bu_id'], uow)
            if business_unit is not None:
                return_payload['bu_id'] = business_unit.bu_id
            else:
                return False, "Invalid BU"

        if 'domain_id' in payload and payload['domain_id'].strip():
            domain = EntityService.get_domain_by_domain_id_code(payload['domain_id'], uow)
            if domain is not None:
                return_payload['domain_id'] = domain.domain_id
            else:
                return False, "Invalid Domain"

        if 'practice_id' in payload and payload['practice_id'].strip():
            practice = EntityService.get_practice_by_practice_id(payload['practice_id'], uow)
            if practice is not None:
                return_payload['practice_id'] = practice.id
            else:
                return False, "Invalid Practice"

        if 'department_id' in payload and payload['department_id'].strip():
            fetch_department = EntityService.get_department_by_name(payload['department_id'], uow)
            if fetch_department is not None:
                return_payload['department_id'] = fetch_department.department_id
            else:
                return False, "Invalid Department"

        if payload['start_date'] is None or payload['start_date'].strip() == "":
            return_payload['start_date'] = fetch_project.start_date

        if payload['end_date'] is None or payload['end_date'].strip() == "":
            return_payload['end_date'] = fetch_project.end_date

        return return_payload, None


def check_course_skills(payload: dict, uow: PathfinderSQLUoW):
    with uow:
        check_skills = uow.session.execute(
            """SELECT count(*) as cand_course_count FROM candidate_courses 
            WHERE :skill = ANY (skills) AND candidate_id = :candidate_id AND course_id = :course_id""",
            dict(
                skill=payload['skill'],
                course_id=payload['course_id'],
                candidate_id=payload['candidate_id']
            )
        ).first()

        if check_skills.cand_course_count > 0:
            return False
        else:
            return True


def check_completed_course(payload: dict, uow: PathfinderSQLUoW):
    with uow:
        check_course = uow.session.execute(
            "SELECT count(*) as cand_course_count FROM candidate_courses WHERE course_id = :course_id AND candidate_id = :candidate_id AND"
            " completed = TRUE",
            dict(
                course_id=payload['course_id'],
                candidate_id=payload['candidate_id']
            )
        ).first()

        if check_course.cand_course_count > 0:
            return False
        else:
            return True


def check_interested_course(payload: dict, uow: PathfinderSQLUoW):
    with uow:
        check_course = uow.session.execute(
            "SELECT count(*) as cand_course_count FROM candidate_courses WHERE course_id = :course_id AND candidate_id = :candidate_id AND"
            " completed = FALSE",
            dict(
                course_id=payload['course_id'],
                candidate_id=payload['candidate_id']
            )
        ).first()

        if check_course.cand_course_count > 0:
            return False
        else:
            return True


def fetch_skill_name(payload: dict, uow: PathfinderSQLUoW):
    with uow:
        skill_name = uow.session.execute(
            "select skill_name from candidate_interested_skills where id = :specialization_id ",
            dict(
                specialization_id=payload['id']
            )
        ).first()
        fetched_skill_name = skill_name[0]
        if fetched_skill_name is not None:
            return fetched_skill_name
        else:
            return False


def fetch_current_role_candidate(candidate_id: str, uow: PathfinderSQLUoW):
    with uow:
        candidate_status = uow.session.execute(
            "SELECT r.role_name FROM candidate c INNER JOIN role r ON CAST(c.role_id AS UUID)=r.id WHERE"
            " candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)).first()

        if candidate_status is None:
            return {'response': False, 'message': 'Unable to fetch current role of candidate'}
        else:
            return candidate_status.role_name


def role_name_by_role_id(role_id: str, uow: PathfinderSQLUoW):
    with uow:
        role_name = uow.session.execute(
            "SELECT role_name FROM role WHERE"
            " id = :role_id",
            dict(role_id=role_id)).first()

        if role_name is None:
            return {'response': False, 'message': 'Unable to fetch role_name'}
        else:
            return role_name


def fetch_skill_detail_by_skill_id(id: str, uow: PathfinderSQLUoW):
    with uow:
        skill_detail = uow.session.execute(
            "SELECT name, skill_type, candidate_id from skill WHERE id = :id", dict(id=id)
        ).first()

        if skill_detail is None:
            return {'response': False, 'message': 'Unable to fetch skill_detail'}
        else:
            return {'response': True, 'skill_detail': skill_detail}


def fetch_certificate_detail_by_id(id: str, uow: PathfinderSQLUoW):
    with uow:
        certificate_detail = uow.session.execute(
            "SELECT candidate_id, title from certificate WHERE id = :id", dict(id=id)
        ).first()
        return certificate_detail


def fetch_work_ex_detail_by_id(id: str, uow: PathfinderSQLUoW):
    with uow:
        work_ex_detail = uow.session.execute(
            "SELECT candidate_id, title from work_experience WHERE id = :id", dict(id=id)
        ).first()
        return work_ex_detail


def fetch_career_path_data_by_id(career_path_id: str, uow: PathfinderSQLUoW):
    with uow:
        bookmark_carrer_path_data = uow.session.execute(
            'select candidate_id, role_name, role_id FROM bookmark_career_path WHERE id = :career_path_id',
            dict(career_path_id=career_path_id)
        ).first()
        if bookmark_carrer_path_data is not None:
            result = {"candidate_id": bookmark_carrer_path_data[0],
                      "role_name": bookmark_carrer_path_data[1],
                      "role_id": bookmark_carrer_path_data[2]}

            return {'result': result, 'response': True}
        else:
            return {'response': False}


def prepare_preferences_ingestion_data(payload: dict, uow: PathfinderSQLUoW):
    role_ids = account_ids = function_ids = grade_ids = []
    location_ids = managers_ids = skill_ids = title_ids = []
    with uow:
        if len(payload['role_preferences']) > 0:
            _roles = list(uow.session.execute(
                """SELECT DISTINCT ON (role_id) id FROM role WHERE role_id IN :role_id_list""",
                dict(role_id_list=tuple(payload['role_preferences']))
            ))
            role_ids = [_roles.id for _roles in _roles]

        if len(payload['account_preferences']) > 0:
            _accounts = list(uow.session.execute(
                """SELECT DISTINCT ON (account_id) id FROM account 
                WHERE account_id IN :account_id_list""", dict(account_id_list=tuple(payload['account_preferences']))
            ))
            account_ids = [_account.id for _account in _accounts]

        if len(payload['function_preferences']) > 0:
            _functions = list(uow.session.execute(
                """SELECT DISTINCT ON (short_name) id FROM function WHERE 
                short_name IN :function_st_name""", dict(function_st_name=tuple(payload['function_preferences']))
            ))
            function_ids = [_function.id for _function in _functions]

        if len(payload['grade_preferences']) > 0:
            _grades = list(uow.session.execute(
                """SELECT DISTINCT ON (grade_code) id FROM grade 
                WHERE grade_code IN :grade_code_list""", dict(grade_code_list=tuple(payload['grade_preferences']))
            ))
            grade_ids = [_grade.id for _grade in _grades]

        if len(payload['location_preferences']) > 0:
            _locations = list(uow.session.execute(
                """SELECT DISTINCT ON (city) id FROM location WHERE city IN :location_list""",
                dict(location_list=tuple(payload['location_preferences']))
            ))
            location_ids = [_location.id for _location in _locations]

        if len(payload['manager_preferences']) > 0:
            _managers = list(uow.session.execute(
                """select id from candidate where candidate_id IN :manager_list""",
                dict(manager_list=tuple(payload['manager_preferences']))
            ))
            managers_ids = [_manager.id for _manager in _managers]

        return {
            "candidate_id": payload['candidate_id'],
            "roles": role_ids,
            "accounts": account_ids,
            "functions": function_ids,
            "grades": grade_ids,
            "locations": location_ids,
            "managers": managers_ids,
            "skills": payload['skill_preferences'],
            "titles": payload['title_preferences']
        }


def prepare_candiate_skill_ingestion_payload(payload: dict):
    try:
        del payload['skill_proficiency']
    except:
        pass
    try:
        del payload['last_used']
    except:
        pass
    try:
        del payload['experience_in_skill']
    except:
        pass
    if not payload.get('cand_skill_id',''):
        payload['cand_skill_id'] = ''


def prepare_certificate_ingestion_payload(payload: dict):
    payload['image_url'] = None
    payload['extension_type'] = None
    payload['file_name'] = None
    payload['expires'] = False
    del payload['certificate_name']
    del payload['valid_till']
    if not payload.get('cand_cert_id',''):
        payload['cand_cert_id'] = ''


def prepare_certificate_write_payload(payload: dict):
    """
    Update payload for the downstream API to function
    correctly
    """
    payload['cand_cert_id'] = ''


def prepare_visa_write_payload(payload: dict):
    """
    Update payload for the downstream API to function
    correctly
    """
    payload['cand_visa_id'] = ''


def prepare_education_write_payload(payload: dict):
    """
    Update payload for the downstream API to function
    correctly
    """
    payload['cand_education_id'] = ''


def prepare_project_write_payload(payload: dict, uow: PathfinderSQLUoW):
    """
    Update payload for the downstream API to function
    correctly
    """
    payload['cand_proj_id'] = ''
    payload['is_company_project'] = None
    payload['parsed_role_name'] = None
    with uow:
        if payload['id'] is not None and payload['id'] != '':
            fetch_prj_cand = uow.session.execute(
                """SELECT CAST(id AS VARCHAR) AS prj_cand_id, parsed_role_name, is_company_project FROM project_candidate WHERE id = :id""",
                dict(id=payload['id'])
            ).first()
            if fetch_prj_cand:
                payload['is_company_project'] = fetch_prj_cand.is_company_project
                payload['parsed_role_name'] = fetch_prj_cand.parsed_role_name


def prepare_skill_write_payload(payload: dict):
    """
    Update payload for the downstream API to function
    correctly
    """
    payload['cand_skill_id'] = ''


def prepare_work_exp_write_payload(payload: dict):
    """
    Update payload for the downstream API to function
    correctly
    """
    payload['cand_work_exp_id'] = ''


def replace_location_with_location_id(payload: dict, uow: PathfinderSQLUoW):
    if 'location' in payload.keys():
        with uow:
            payload['location_id'] = None
            if payload['location'] is not None and payload['location'] != '':
                fetch_location = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS location_id FROM location WHERE LOWER(city) = :city""",
                    dict(city=str(payload['location']).lower())
                ).first()
                if fetch_location:
                    payload['location_id'] = fetch_location.location_id
            del payload['location']


def prepare_project_candidate_ingestion_payload(payload: Dict, uow: PathfinderSQLUoW, project_update=False):
    return_payload = payload.copy()
    if 'parsed_role_name' not in return_payload:
        return_payload['parsed_role_name'] = None
    if 'is_company_project' not in return_payload:
        return_payload['is_company_project'] = None
    if 'cand_proj_id' not in return_payload:
        return_payload['cand_proj_id'] = ''
    with uow:
        if return_payload['role_id'] is not None and return_payload['role_id'] != '':
            role = uow.session.execute(
                """SELECT CAST(id AS VARCHAR) AS role_id FROM role WHERE role_id = :role_id""",
                dict(role_id=return_payload['role_id'])
            ).first()
            if role is not None:
                return_payload['role_id'] = role.role_id
            else:
                return False,"Invalid Role"
        else:
            return_payload['role_id'] = None
        #
        if return_payload['account_id'] is not None and return_payload['account_id'] != '':
            account = uow.session.execute(
                """SELECT CAST(id AS VARCHAR) AS account_id  FROM account WHERE account_id = :account_id""",
                dict(account_id=return_payload['account_id'])
            ).first()
            if account is not None:
                return_payload['account_id'] = account.account_id
            else:
                return False,"Invalid Account"
        else:
            return_payload['account_id'] = None
        #
        project = uow.session.execute(
            """SELECT CAST(id AS VARCHAR) AS project_id, name AS project_name  FROM project_job WHERE project_id = :project_id""",
            dict(project_id=return_payload['project_id'])
        ).first()
        if project is not None:
            return_payload['project_name'] = project.project_name
        else:
            return False, "Invalid Project"

        return return_payload, None


def prepare_application_ingestion_payload(payload: Dict):
    if payload['application_status'] is None or payload['application_status'].strip() == '':
        payload['application_status'] = 'applied'
    else:
        payload['application_status'] = payload['application_status'].strip()

    if payload['applied_on'] is None or payload['applied_on'].strip() == '':
        payload['applied_on'] = datetime.now()


def prepare_candidate_index_data(candidate_id: str, uow: PathfinderSQLUoW):
    with uow:
        candidate_dict = {'candidate_id': candidate_id, 'first_name': None, 'last_name': None, 'email': None,
                          'title': None, 'date_of_joining': None,
                          'certificate': None, 'education': None, 'work_experience': None, 'visa': None,
                          'project_candidate': None, 'subsidiary_id': None, 'role_id': None, 'location_id': None,
                          'function': None, 'line_manager_id': None, 'picture_url': None, 'resume_url': None,
                          'grade_id': None, 'linkedin': None, 'twitter': None, 'stackoverflow': None, 'github': None,
                          'new_user': None, 'resume_ext': None, 'total_exp': None, 'applying_jobs': None}

        candidate_details = uow.session.execute(
            "SELECT * FROM candidate WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_dict['candidate_id'])
        ).first()

        if candidate_details is not None:
            candidate_dict['first_name'] = candidate_details.first_name
            candidate_dict['last_name'] = candidate_details.last_name
            candidate_dict['email'] = candidate_details.email
            candidate_dict['title'] = candidate_details.title
            candidate_dict['date_of_joining'] = candidate_details.date_of_joining
            candidate_dict['subsidiary_id'] = candidate_details.subsidiary_id
            candidate_dict['role_id'] = candidate_details.role_id
            candidate_dict['location_id'] = candidate_details.location_id
            candidate_dict['function'] = candidate_details.function
            candidate_dict['line_manager_id'] = candidate_details.line_manager_id
            candidate_dict['picture_url'] = candidate_details.picture_url
            candidate_dict['resume_url'] = candidate_details.resume_url
            candidate_dict['grade_id'] = candidate_details.grade_id
            candidate_dict['linkedin'] = candidate_details.linkedin
            candidate_dict['twitter'] = candidate_details.twitter
            candidate_dict['stackoverflow'] = candidate_details.stackoverflow
            candidate_dict['github'] = candidate_details.github
            candidate_dict['new_user'] = candidate_details.new_user
            candidate_dict['resume_ext'] = candidate_details.resume_ext
            candidate_dict['total_exp'] = candidate_details.total_exp
            candidate_dict['applying_jobs'] = candidate_details.applying_jobs

        certificate = uow.session.execute("select title,certificate_id,skills,valid_from,"
                                          "valid_to,issued_by,expires from certificate WHERE candidate_id = "
                                          ":candidate_id",
                                          dict(candidate_id=candidate_dict['candidate_id'])
                                          ).first()

        if certificate is not None:
            certificate_list = []
            if len(certificate) > 0:
                for r in certificate:
                    temp = dict(r)
                    certificate_list.append(temp)

        candidate_dict['certificate'] = certificate_list

        education = uow.session.execute("select institute,course,start_date,end_date,"
                                        "location_id,score,studying from education WHERE candidate_id = "
                                        ":candidate_id",
                                        dict(candidate_id=candidate_dict['candidate_id'])
                                        ).first()

        if education is not None:
            education_list = []
            if len(education) > 0:
                for r in education:
                    temp = dict(r)
                    education_list.append(temp)

        candidate_dict['education'] = education_list

        work_experience = uow.session.execute("select title,start_date,end_date,"
                                              "company,employment_type,location,responsibilities from work_experience "
                                              "WHERE candidate_id = "
                                              ":candidate_id",
                                              dict(candidate_id=candidate_dict['candidate_id'])
                                              ).first()

        if work_experience is not None:
            work_experience_list = []
            if len(work_experience) > 0:
                for r in work_experience:
                    temp = dict(r)
                    work_experience_list.append(temp)

        candidate_dict['work_experience'] = work_experience_list

        visa = uow.session.execute("select visa_type,country,valid_from,valid_till"
                                   " from visa WHERE candidate_id = "
                                   ":candidate_id",
                                   dict(candidate_id=candidate_dict['candidate_id'])
                                   ).first()

        if visa is not None:
            visa_list = []
            if len(visa) > 0:
                for r in visa:
                    temp = dict(r)
                    visa_list.append(temp)

        candidate_dict['visa'] = visa_list

        project_candidate = uow.session.execute("select project_name,project_id,assignment_start_date,"
                                                "assignment_end_date,responsibilities,is_current_employee,skills,"
                                                "role_id,account_id, allocation_percentage,members,parsed_role_name "
                                                "from work_experience "
                                                "WHERE candidate_id = "
                                                ":candidate_id",
                                                dict(candidate_id=candidate_dict['candidate_id'])
                                                ).first()

        if project_candidate is not None:
            project_candidate_list = []
            if len(project_candidate) > 0:
                for r in project_candidate:
                    temp = dict(r)
                    project_candidate_list.append(temp)

        candidate_dict['project_candidate'] = project_candidate_list

        tenant_info = uow.session.execute("select tenant_id, client_id WHERE candidate_id = "
                                          ":candidate_id",
                                          dict(candidate_id=candidate_dict['candidate_id'])
                                          ).first()
        if tenant_info is not None:
            candidate_dict['tenant_id'] = tenant_info.tenant_id
            candidate_dict['client_id'] = tenant_info.client_id

        return candidate_dict


def prepare_application_index_data(job_id:str,uow: PathfinderSQLUoW):
    pass


def fetch_filtered_candidate_data(
        uow: PathfinderSQLUoW, start_date: str, end_date: str, location: str, project: str
):
    if not start_date and not end_date and not location:
        start_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        end_date = datetime.now().strftime("%Y-%m-%d")
    if location and project:
        candidates = list(uow.session.execute(
            """
            SELECT candidate_id FROM candidate 
            WHERE update_time::date > :start_date 
                AND update_time::date <= :end_date
                AND location_id IN (
                    SELECT id FROM location WHERE LOWER(city)=:location
                ) AND candidate_id IN (
                    SELECT candidate_id FROM project_candidate WHERE project_id=:project_id
                )
            """, dict(start_date=start_date,  end_date=end_date, ocation=location, project_id=project)
        ))
    elif start_date and end_date and location:
        candidates = list(uow.session.execute(
            """
            SELECT candidate_id FROM candidate 
            WHERE update_time::date > :start_date 
                AND update_time::date <= :end_date
                AND location_id IN (
                    SELECT id FROM location WHERE city=:location
                )
            """,  dict(start_date=start_date, end_date=end_date, location=location)
        ))
    elif project:
        candidates = list(uow.session.execute(
            """
            SELECT candidate_id FROM candidate 
            WHERE update_time::date > :start_date 
                AND update_time::date <= :end_date
                AND candidate_id IN (
                    SELECT candidate_id FROM project_candidate WHERE project_id=:project_id
                )
            """, dict(start_date=start_date, end_date=end_date, project_id=project)
        ))
    elif location:
        candidates = list(uow.session.execute(
            """
            SELECT candidate_id FROM candidate 
            WHERE location_id IN (SELECT id FROM location WHERE city=:location)
            """, dict(location=location)
        ))
    else:
        candidates = list(uow.session.execute(
            """SELECT candidate_id FROM candidate"""
        ))
    candidate_ids = tuple(candidate.candidate_id for candidate in candidates)
    return candidate_ids


def fetch_filtered_jobs_data(
    uow: PathfinderSQLUoW, start_date: str, end_date: str, location: str, project: str
):
    if not start_date and not end_date and not location:
        start_date = (datetime.now() - timedelta(days=31)).strftime("%Y-%m-%d")
        end_date = datetime.now().strftime("%Y-%m-%d")
    if location and project:
        jobs = list(uow.session.execute(
            """select job_id from job where posted_date::date > :start_date and posted_date::date <= :end_date
             and location_id in (select id from location where lower(city)=:location) and
              project_id=:project_id;""",
            dict(start_date=start_date,
                 end_date=end_date,
                 location=location,
                 project_id=project)
        ))
    elif start_date and end_date and location:
        jobs = list(uow.session.execute(
            """select job_id from job where posted_date::date > :start_date and posted_date::date <= :end_date
             and location_id in (select id from location where city=:location);""",
            dict(start_date=start_date,
                 end_date=end_date,
                 location=location)))
    elif project:
        jobs = list(uow.session.execute(
            """select job_id from job where posted_date::date > :start_date and posted_date::date <= :end_date
             and project_id=:project_id;""",
            dict(start_date=start_date,
                 end_date=end_date,
                 project_id=project)))
    elif location:
        jobs = list(uow.session.execute(
            """select job_id from job where location_id::text in (select id::text from location where city=:location);""",
            dict(location=location)))
    else:
        jobs = list(uow.session.execute(
            """select job_id from job;"""
        ))

    jobs = tuple(job[0] for job in jobs)
    return jobs

def send_job_notification(candidate_id: str, job_id: str, status: str, rules_services: RulesController, tenant_id, applied_on: str=None):
    applied_on = applied_on.strftime('%Y-%m-%d %H:%M:%S') if applied_on else datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    payload = {
        "job_id": job_id,
        "candidate_id": candidate_id,
        "application_status": status,
        "applied_on": applied_on,
        "client": tenant_id
    }
    return rules_services.update_job_notification(payload, tenant_id)


def send_express_interest(candidate_id: str, role_id: str, role_name: str, rules_services: RulesController, tenant_id):
    payload = {
        "candidate_id": candidate_id,
        "role_id": role_id,
        "role_name": role_name,
        "client": tenant_id
    }
    return rules_services.update_express_interest(payload, tenant_id)

def _check_3_months_reject_status(d):
    temp = {}
    temp[d['job_id']] = d
    if temp[d['job_id']]['rejected_date'] is not None and temp[d['job_id']]['application_status'] == 'rejected':
        rejected_date = d['rejected_date']
        import pytz
        today = datetime.now(pytz.timezone('Asia/Kolkata')).date()
        diff = (today.year - rejected_date.year) * 12 + today.month - rejected_date.month
        temp[d['job_id']]['rejected_date'] = rejected_date.strftime("%Y-%m-%d")
        if diff > 3:
            temp[d['job_id']]['can_apply'] = True
            temp[d['job_id']]['eligible_status'] = True
            temp[d['job_id']]['reject_disable'] = True
        else:
            temp[d['job_id']]['can_apply'] = False
            temp[d['job_id']]['eligible_status'] = False

    if temp[d['job_id']]['release_date'] is not None and temp[d['job_id']]['application_status'] == 'approved':
        release_date = d['release_date']
        temp[d['job_id']]['release_date'] = release_date.strftime("%Y-%m-%d")

    return temp


def line_manager_approved_rejected_details(candidate_id: str, job_id: str or list, uow: PathfinderSQLUoW,
                                           tenant_id: str, elastic: ElasticUoW, email_status_check: bool):
    tenants = app.config['ETC'].get('tenants_require_approval_pending', []) if app.config['APP_MODE'] != 'dev' \
        else eval(app.config['ETC'].get('tenants_require_approval_pending', []))
    feedback_tenant = app.config['ETC'].get('tenants_require_feedback_loop', []) if app.config['APP_MODE'] != 'dev' \
        else eval(app.config['ETC'].get('tenants_require_approval_pending', []))
    with uow:
        if tenant_id in tenants:
            withdraw_check = uow.session.execute("SELECT application_status, applied_on FROM candidate_application_custom WHERE candidate_id = :candidate_id AND"
                                                 " job_id = :job_id AND application_status = :withdraw",
                                                 dict(candidate_id=candidate_id, job_id=job_id, withdraw='withdraw')
                                                ).first()
            if withdraw_check is not None:
                return {job_id:{
                                "application_status":"withdraw",
                                "job_id": job_id,
                                "rejected": None,
                                "release_date": None
                                }
                       }
            query = "SELECT job_id, rejected, rejected_date, release_date,\
            application_status, applied_on FROM candidate_application_custom "
            if isinstance(job_id, str):
                query = query + " WHERE candidate_id = :candidate_id AND job_id = :job_id"
                lm_approval_data = uow.session.execute(
                    query,
                    dict(candidate_id=candidate_id, job_id=job_id)
                    ).first()
                if lm_approval_data is not None:
                    lm_approval_data = dict(lm_approval_data)
                    lm_approval_data['applied_on'] = lm_approval_data['applied_on'].strftime('%Y-%m-%d') if lm_approval_data['applied_on'] else None

            if isinstance(job_id, list):
                query = query + "WHERE candidate_id = :candidate_id AND job_id IN :job_id",
                job_id = tuple(set(job_id))
                lm_approval_data = list(uow.session.execute(
                    query,
                    dict(candidate_id=candidate_id, job_id=job_id)
                    ))

            final_results = {}
            if lm_approval_data is not None:
                if isinstance(lm_approval_data, dict):
                    data = _check_3_months_reject_status(lm_approval_data)
                    if data is not {}:
                        final_results.update(data)

                if isinstance(lm_approval_data, list):
                    for d in lm_approval_data:
                        d = dict(d)
                        data = _check_3_months_reject_status(lm_approval_data)
                        if data is not {}:
                            final_results.update(data)

            # check current status
            if tenant_id in feedback_tenant and email_status_check is True:
                rr_status = job_application_status_for_lm_approval(uow, candidate_id, job_id,
                                                                   final_results[job_id]['application_status'], elastic)
                if rr_status is not None:
                    final_results[job_id]['application_status'] = rr_status
            return final_results

        return {}


def send_application_status(candidate_id: str, job_id: str, release_date:datetime, rejected_date: datetime, application_status:str,\
                            rejected:bool, rejection_reason: str, additional_comment: str, rules_services: RulesController, tenant_id):
    payload = {
        "candidate_id": candidate_id,
        "job_id": job_id,
        "release_date": release_date,
        "rejected_date": rejected_date,
        "application_status":application_status,
        "rejected": rejected,
        "reason": rejection_reason,
        "additional_comment": additional_comment
    }
    return rules_services.update_app_status(payload, tenant_id)

def update_candidate_application_custom(payload: dict, uow: PathfinderSQLUoW, rules_services: RulesController, tenant_id):
    approval_check = False
    tenants = app.config['ETC'].get('tenants_require_approval_pending', []) if app.config['APP_MODE'] != 'dev' \
        else eval(app.config['ETC'].get('tenants_require_approval_pending', []))
    if reqparse.request.headers.get('TENANT-ID') in tenants:
        approval_pending_check = uow.session.execute("SELECT application_status FROM candidate_application_custom "
                " WHERE candidate_id = :candidate_id AND job_id = :job_id ",
                dict(candidate_id=payload['candidate_id'], job_id=payload['job_id'])
                ).first()
        if approval_pending_check is not None:
            if approval_pending_check.application_status == 'approval_pending':
                approval_check = True
    payload = {
        "candidate_id": payload['candidate_id'],
        "job_id": payload['job_id'],
        "release_date": None,
        "rejected_date": None,
        "application_status": 'withdraw',
        "rejected": None
    }
    resp = rules_services.update_app_status(payload, tenant_id)
    if resp.get('status', False):
        return True, approval_check
    return False, approval_check


def get_resume_url(candidate_id: str, uow: PathfinderSQLUoW, minio_obj):
    with uow:
        candidate_fetch = uow.session.execute("SELECT CAST(id AS VARCHAR) as id, resume_ext,resume_uploaded_name, resume_url FROM "
                                              "candidate WHERE candidate_id = :candidate_id",
                                              dict(candidate_id=candidate_id)).first()
        if not candidate_fetch:
            raise TdpException(TEM.CANDIDATE_NOT_FOUND_SQL, TEC.CANDIDATE_NOT_FOUND_SQL)

        if not candidate_fetch.resume_ext or not candidate_fetch.resume_uploaded_name:
            raise TdpException(TEM.RESUME_NAME_NOT_FOUND, TEC.RESUME_NAME_NOT_FOUND)

        # key = str(candidate_fetch.resume_uploaded_name.split(".")[0]+'_'+str(candidate_fetch.id)).replace('-', '') + '.' + candidate_fetch.resume_ext
        key = str(candidate_fetch.resume_url).replace("-", "")
        # file_url_object = minio_obj.fetch(None, key, generate_url=True, minutes=5)
        file_url_object = minio_obj.get_object_url(None, key, generate_url=True, minutes=5)
        if not file_url_object['success']:
            raise TdpException(TEM.RESUME_URL_GENERATION_FAILED, TEC.RESUME_URL_GENERATION_FAILED)

        try:
            if file_url_object['data'] is not None or file_url_object['data'] != '':
                # minio_obj.delete_object(None, file_url_object['data'])
                minio_obj.delete_object(None, key)

                # mime_type = mimetypes.guess_type(key)[0]
                # file_ext = mimetypes.guess_extension(mime_type)
                # resume_uploaded_name = candidate_fetch.resume_uploaded_name
                return {'resume': candidate_fetch.resume_uploaded_name}
                    # 'url': file_url_object['data'],
                    # 'mime_type': mime_type,
                    # 'file_extension': file_ext,
                    # 'resume_uploaded_name': resume_uploaded_name
        except MaxRetryError as ex:
            raise TdpException(TEM.CONNECTION_REFUSED, TEC.CONNECTION_REFUSED)

def check_applied_date_for_withdrawn_jobs(payload:dict,uow: PathfinderSQLUoW):
    with uow:
        result = uow.session.execute(
            "SELECT applied_on FROM applications WHERE candidate_id = :candidate_id AND "
            "job_id = :job_id",
            dict(candidate_id=payload['candidate_id'], job_id=payload['job_id'])
        ).first()
        if result is not None:
            applied_date = result.applied_on
            return applied_date
        else:
            return False



def check_application_withdraw_check(payload: dict, candidate_id,tenant_id,uow: PathfinderSQLUoW):
    with uow:
        for job in payload:

            if tenant_id == "pathfinder-hcl":
                result = uow.session.execute(
                    "SELECT iwo_status FROM candidate_application_custom WHERE candidate_id = :candidate_id AND "
                    "job_id = :job_id",
                    dict(candidate_id=candidate_id, job_id=job['job_id'])
                ).first()

                if result is not None:
                    status = result.iwo_status
                    if status=="proposed" and job['card_details']['application_status']=='applied':
                        job['card_details']['application_status']='proposed to IWO'

        return payload
        #             else:
        #                 return True
        #         return True
        # else:
        #     return True
            # payload = {
            #     "candidate_id": candidate_id
            # }
            #data = rules_services.fetch_app_status(payload, tenant_id)


            #return rules_services.fetch_app_status(payload, tenant_id)

def check_bench_status(candidate_id:str,tenant_id,uow: PathfinderSQLUoW):
    tenant_access_control = TenantAccessController(tenant_id)
    bench_statuses = tenant_access_control.get_bench_statuses()
    with uow:
        if tenant_id == "pathfinder-hcl":
            result = uow.session.execute(
                "SELECT deployment_status FROM candidate_custom WHERE candidate_id = :candidate_id",
                dict(candidate_id=candidate_id)
            ).first()

            if result is not None:
                status = result[0]
                if status in bench_statuses:
                    return True
            return False

        else:
            return False

def rejected_status(candidate_id: str, tenant_id,uow: PathfinderSQLUoW):
    with uow:
        if tenant_id == "pathfinder-hcl":
            rejected = list(uow.session.execute(
                "SELECT rejected FROM candidate_application_custom WHERE candidate_id = :candidate_id",
                dict(candidate_id=candidate_id)
            ))
            rejected_status = [job[0] for job in rejected]
            if 'rejected' in rejected_status:
                return True
            else:
                False

        else:
            False

def prepare_job_grade_ingestion_data(payload: Dict, uow: PathfinderSQLUoW):
    low_grade = EntityService.get_grade_by_grade_code(payload['low_band'], uow)
    if low_grade is None:
        raise CustomException("Low " + TEM.GRADE_CODE_NOT_FOUND.value, TEC.GRADE_CODE_NOT_FOUND.value)

    high_grade = EntityService.get_grade_by_grade_code(payload['high_band'], uow)
    if high_grade is None:
        raise CustomException("High " + TEM.GRADE_CODE_NOT_FOUND.value, TEC.GRADE_CODE_NOT_FOUND.value)

    return {
        "low_grade": low_grade.grade_id,
        "high_grade": high_grade.grade_id,
        "job_id": payload["job_id"],
        "job_name": payload["job_name"]
    }


def prepare_job_subgrade_ingestion_data(payload: Dict, uow: PathfinderSQLUoW):
    low_subgrade = EntityService.get_sub_grade_by_sub_grade_code(payload['low_subband'], uow)
    if low_subgrade is None:
        raise CustomException("Low " + TEM.SUB_GRADE_CODE_NOT_FOUND.value, TEC.SUB_GRADE_CODE_NOT_FOUND.value)

    high_subgrade = EntityService.get_sub_grade_by_sub_grade_code(payload['high_subband'], uow)
    if high_subgrade is None:
        raise CustomException("High " + TEM.SUB_GRADE_CODE_NOT_FOUND.value, TEC.SUB_GRADE_CODE_NOT_FOUND.value)

    return {
        "low_subgrade": low_subgrade.sub_grade_id,
        "high_subgrade": high_subgrade.sub_grade_id,
        "job_id": payload["job_id"],
        "job_name": payload["job_name"]
    }


def update_job_function_id(payload: Dict, uow: PathfinderSQLUoW):
    job = EntityService.get_job_by_code(payload["job_id"], uow)
    if job is None:
        raise TdpException(TEM.JOB_NOT_FOUND, TEC.JOB_NOT_FOUND)

    job_family = EntityService.get_function_by_short_name(payload["jobfamily_id"], uow)
    if job_family is None:
        raise TdpException(TEM.JOB_FAMILY_NOT_FOUND, TEC.JOB_FAMILY_NOT_FOUND)

    return pathfinder_commands.UpsertJobFunctionIngestion(
        job_id=payload["job_id"],
        job_name=payload["job_title"],
        function_id=job_family.function_id
    )


def get_data_through_graphql_endpoint(headers_dict: dict, table_name: str, payload: dict):
    """
    This method is used for fetching our data through graphql engine using graphql endpoints and filter w.r.t payloads
    Args:
        headers_dict: Headers of the request
        table_name: required table name
        payload: filter payload
    Return:
        filtered data as json
    """
    graphql_resource = app.config['HASURA_DATA_ACCESS']
    key_list = list(payload.keys())
    if headers_dict['hasura-secret-key'] != graphql_resource.get('hasura_admin_secret'):
        return [False, 401]
    allowed_tables = graphql_resource.get('allowed_tables', []) if app.config['APP_MODE'] != 'dev' \
        else eval(graphql_resource.get('allowed_tables', []))
    allowed_payloads = graphql_resource.get(f'{table_name}_payload', []) if app.config['APP_MODE'] != 'dev' \
        else eval(graphql_resource.get(f'{table_name}_payload', []))
    for key in key_list:
        if key not in allowed_payloads:
            return [False, 422, key]
    if table_name not in allowed_tables:
        return [False, 404]
    graphql_endpoint = graphql_resource.get('graphql_end_point') + f'/{table_name}'
    bulk_response = requests.get(graphql_endpoint, headers=headers_dict)

    # This is Temporary solution, DevOps team working on it for permanent solution
    # since we are retrieve huge amount of data from graphql, it needs some time gap to load the bulk data.
    # so as per the instruction given by Devops team, we are putting a time gap 20secs after the graphQL api call
    sleep(20)

    if bulk_response.status_code != 200:
        return [False, bulk_response.status_code]
    bulk_data = bulk_response.json()
    table_index = app.config['TABLE_NAME_INDEX']
    final_output = data_framing_and_filtering_data(bulk_data, table_name, payload, table_index)
    if not final_output:
        return [False, 500]
    return [True, json.loads(final_output)]


def job_application_status_for_lm_approval(uow: PathfinderSQLUoW, candidate_id: str, job_id: str,
                                           application_status: str, elastic: ElasticUoW):
    """
    This method is used for returning application status of RR in line manager approval email.
    Args:
        uow (PathfinderSQLUoW): Pathfinder sql uow.
        candidate_id: candidate id of current user
        job_id: current job_id
        application_status: current application status
        elastic: Pathfinder elastic uow
    Return:
        corresponding application status
    """
    with uow:
        has_active_allocation, has_future_allocation, is_virtual_bench, is_rotation_eligible = candidate_eligibility_details(candidate_id, uow)
        job_application_status = application_status

        # Fetching candidates allocation info
        current_allocation, future_allocation, target_allocation, remaining_allocation, billable_flag = candidate_current_and_future_allocations(
            candidate_id, elastic)
        current_candidate_selected_job_data = list(uow.session.execute(
            "SELECT job_id, candidate_id, job_allocation_percent, constructs FROM job_custom WHERE candidate_id = "
            ":candidate_id",
            dict(candidate_id=candidate_id)
        ))
        current_job_allocations = uow.session.execute(
                        "SELECT job_id, job_allocation_percent, constructs FROM job_custom WHERE job_id = :job_id",
                        dict(job_id=job_id)
                    ).first()
        selected_job_details = list(uow.session.execute(
            "SELECT job_id, candidate_id, job_allocation_percent, constructs FROM job_custom WHERE job_id IN "
            "(select job_id from job where demand_status IN :demand_status AND job_id = :job_id)",
            dict(demand_status=('fulfilled', 'Fulfilled'), job_id=job_id)
        ))
        applied_rr = list(uow.session.execute(
            "SELECT job_id FROM candidate_application_custom WHERE candidate_id = :candidate_id"
            " AND application_status NOT IN :application_status"
            " UNION "
            "SELECT job_id FROM applications WHERE candidate_id = :candidate_id"
            " UNION "
            "SELECT job_id FROM express_interest WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id, reject_status='False', application_status=('withdraw', 'rejected'))
        ))
        job_data = uow.session.execute(
            "SELECT job_id, start_date, end_date, demand_status FROM job WHERE job_id = :job_id",
            dict(job_id=job_id)
        ).first()
        job_construct = get_job_construct_of_current_job(job_data, current_job_allocations)
        applied_jobs = []
        for r in applied_rr:
            applied_jobs.append(r['job_id'])
        if len(selected_job_details) > 0 and len(current_candidate_selected_job_data) > 0:
            candidate_fulfilled_list = []
            for job_item in current_candidate_selected_job_data:
                candidate_fulfilled_list.append(job_item['job_id'])
            job_wise_data = selected_job_details[0]
            if job_wise_data['job_id'] in candidate_fulfilled_list:
                return 'selected'
            else:
                if job_wise_data['candidate_id'] != candidate_id:
                    job_application_status = 'Job Fulfilled and Closed'
        elif len(selected_job_details) > 0 and len(current_candidate_selected_job_data) == 0 and selected_job_details[0]['job_id'] in applied_jobs:
            return 'Job Fulfilled and Closed'
        elif len(selected_job_details) == 0 and len(current_candidate_selected_job_data) > 0:
            if any(item[0] in applied_jobs for item in current_candidate_selected_job_data):
                current_job = uow.session.execute(
                    "SELECT job_id, job_allocation_percent, constructs FROM job_custom WHERE job_id = :job_id",
                    dict(job_id=job_id)
                ).first()
                if current_job is None:
                    return job_application_status
                job_application_status = application_status_wrt_allocation_flags(job_construct, future_allocation,
                                          remaining_allocation, has_active_allocation, is_virtual_bench,
                                          is_rotation_eligible, has_future_allocation, billable_flag, job_application_status)

        current_date = date.today()
        job_end_date = job_data['end_date']
        if current_date > job_end_date and job_application_status not in ['selected', 'Job Fulfilled and Closed']:
            job_application_status = 'Job Expired - Inactive'
        else:
            if job_data['demand_status'] == 'close' or job_data['demand_status'] == 'cancelled':
                job_application_status = 'Job Cancelled - Inactive'
        if job_application_status in status_string:
            job_application_status = status_string[job_application_status]
        return job_application_status


def fetch_job_application_status(candidate_job, current_job, job, candidate_id, applied_jobs, running_job_data,
                                 job_date_data, uow, elastic):
    """
    This method is used for modifying application status of a job application according to fulfilled jobs
    Return : updated application status
    """
    with uow:
        # Fetching candidate target allocation and eligibility info
        has_active_allocation, has_future_allocation, is_virtual_bench, is_rotation_eligible = candidate_eligibility_details(candidate_id, uow)
        job_application_status = job['iwo_status'] if job['iwo_status'] else ('applied' if job['application_status'] == 'approved' else job['application_status'])

        # Fetching candidates allocation info
        current_allocation, future_allocation, target_allocation, remaining_allocation, billable_flag = candidate_current_and_future_allocations(
            candidate_id, elastic)

        # Fetching job constructs
        job_construct = get_job_construct_of_current_job(job_date_data, running_job_data)

        # Checking current job is fulfilled/available for the current user/any user and updating the application status
        if len(current_job) > 0 and len(candidate_job) > 0:
            candidate_fulfilled_list = []
            for job_item in candidate_job:
                candidate_fulfilled_list.append(job_item['job_id'])
            job_wise_data = current_job[0]
            if job_wise_data['job_id'] in candidate_fulfilled_list:
                return 'selected'
            if job_wise_data['job_id'] in applied_jobs:
                job_application_status = application_status_wrt_allocation_flags(job_construct, future_allocation,
                                                        remaining_allocation, has_active_allocation, is_virtual_bench,
                                                        is_rotation_eligible, has_future_allocation, billable_flag,
                                                                                 job_application_status)
                if job_wise_data['candidate_id'] != candidate_id:
                    return 'Job Fulfilled and Closed'
        elif len(current_job) > 0 and len(candidate_job) == 0 and current_job[0]['job_id'] in applied_jobs:
            return 'Job Fulfilled and Closed'
        elif len(current_job) == 0 and len(candidate_job) > 0:
            job_application_status = application_status_wrt_allocation_flags(job_construct, future_allocation, remaining_allocation,
                                                                             has_active_allocation, is_virtual_bench, is_rotation_eligible,
                                                                             has_future_allocation, billable_flag, job_application_status)
        return job_application_status


def availability_of_job_wrt_dates(candidate_id, elastic, start_date):
    """
    This method is for comparing the end date of employee project and start date of applied jobs
    Args:
        candidate_id: candidate id of user
        elastic: Elastic UoW
        start_date: start date of applied job
    Returns:
        True - When start date applied job greater than candidates project's end date
        else False
    """
    with elastic:
        candidate_info = elastic.elastic_repo.get_candidate_by_id(candidate_id)
        candidate_constructs = candidate_info["_source"].get("project_candidate", None)
        employee_constructs = sorted(candidate_constructs,
                                     key=lambda candidate_construct: candidate_construct['start_date'])
        if employee_constructs is None or employee_constructs == []:
            return [False, False]
        latest_construct, oldest_construct = employee_constructs[-1], employee_constructs[0]
        job_start_date = datetime.strptime(latest_construct['start_date'], '%Y-%m-%d').date()
        job_end_date = datetime.strptime(latest_construct['end_date'], '%Y-%m-%d').date()
        if (start_date >= job_end_date) or (start_date <= job_start_date):
            return [True, True]
        return [False, True]


def prepare_preference_event_payload(preference_payload):
    """ method for preparing event payload on preference ingestion"""
    label_maps = {"account_preferences":"accounts","function_preferences":"functions","grade_preferences":"grades","location_preferences":"locations",
                  "role_preferences":"roles","title_preferences":"titles","skill_preferences":"skills","manager_preferences":"managers",
                  }
    event_payload = {label_maps[key]:preference_payload.get(key) for key in label_maps}
    return event_payload


def data_framing_and_filtering_data(bulk_data, table_name, payload, table_index_values):
    """
    This method is used for creating data frames w.r.t given bulk data response
    Args:
         bulk_data: data retrieved from graphql API
         table_name: corresponding table name
         payload: filter payload
         table_index_values: entity name corresponding to table name
    Return:
         filtering data as json
    """
    df = pd.DataFrame()
    try:
        if table_name in table_index_values:
            index_name = table_index_values.get(table_name)
            base_data = bulk_data[index_name]
            df1 = pd.DataFrame(base_data)
            if table_name == 'candidate':
                candidate_custom_data = bulk_data['candidate_custom']
                df2 = pd.DataFrame(candidate_custom_data)
                df = df1.join(df2.set_index('candidate_id'), on='candidate_id')
            elif table_name == 'preferences':
                location_preferences = bulk_data['location_preferences']
                grade_preferences = bulk_data['grade_preferences']
                role_preferences = bulk_data['role_preferences']
                skill_preferences = bulk_data['skill_preferences']
                title_preferences = bulk_data['title_preferences']
                function_preferences = bulk_data['function_preferences']

                grade = pd.DataFrame(grade_preferences)
                title = pd.DataFrame(title_preferences)
                skill = pd.DataFrame(skill_preferences)
                location = pd.DataFrame(location_preferences)
                role = pd.DataFrame(role_preferences)
                function = pd.DataFrame(function_preferences)

                pref_grade = df1.join(grade.set_index('preferences_id'), on='id')
                pref_grade_title = pref_grade.join(title.set_index('preferences_id'), on='id')
                pref_grade_title_skill = pref_grade_title.join(skill.set_index('preferences_id'), on='id')
                pref_grade_title_skill_loc = pref_grade_title_skill.join(location.set_index('preferences_id'), on='id')
                pref_grade_title_skill_loc_role = pref_grade_title_skill_loc.join(role.set_index('preferences_id'), on='id')
                df = pref_grade_title_skill_loc_role
                if not function.empty:
                    df = pref_grade_title_skill_loc_role.join(function.set_index('preferences_id'), on='id')
            else:
                df = df1
    except ValueError as e:
        return False
    filter_query = query_for_data_filtering(payload)
    if df.empty or filter_query is False:
        return False
    filtered_data_frame = df
    if filter_query != '':
        filtered_data_frame = df.query(filter_query)
    if 'page_num' in payload and payload['page_num'] is not None and payload['page_num'] != "":
        page_num = int(payload['page_num'])
        page_size = int(app.config['HASURA_DATA_ACCESS'].get('page_size'))
        offset = page_size * (page_num - 1)
        filtered_data_frame = filtered_data_frame[offset:offset+page_size]
    return_response = filtered_data_frame.to_json(orient='records')
    return return_response


def query_for_data_filtering(payload: dict):
    """
    This method used to create search query w.r.t given payload
    Args:
        payload: payload from the request
    Return:
        filter query as string format
    """
    graphql_resource = app.config['HASURA_DATA_ACCESS']
    exact_value_fields = graphql_resource.get('exact_value_fields', []) if app.config['APP_MODE'] != 'dev' \
        else eval(graphql_resource.get('exact_value_fields', []))
    boolean_fields = graphql_resource.get('boolean_fields', []) if app.config['APP_MODE'] != 'dev' \
        else eval(graphql_resource.get('boolean_fields', []))
    date_fields = graphql_resource.get('date_fields', []) if app.config['APP_MODE'] != 'dev' \
        else eval(graphql_resource.get('date_fields', []))
    integer_range_fields = graphql_resource.get('integer_range_fields', []) if app.config['APP_MODE'] != 'dev' \
        else eval(graphql_resource.get('integer_range_fields', []))
    filter_string_list = []
    key_list = list(payload.keys())
    for key in key_list:
        if payload[key] is not None and payload[key] != "" and payload[key] != []:
            if key in exact_value_fields:
                filter_string = f'{key} == "{payload[key]}"'
                filter_string_list.append(filter_string)
            elif key in date_fields:
                if key == 'date_of_joining':
                    date_data = string_type_into_date(payload[key], True)
                else:
                    date_data = string_type_into_date(payload[key])
                if not date_data:
                    return False
                filter_string = f'{key} >= "{date_data[0]}" & {key} < "{date_data[1]}"'
                filter_string_list.append(filter_string)
            elif key in boolean_fields:
                bool_flag = payload[key]
                filter_string = f'{key} == {bool_flag}'
                filter_string_list.append(filter_string)
            elif key in integer_range_fields:
                integer_range = payload[key]
                if len(integer_range) == 1:
                    filter_string = f'{key} == {integer_range[0]}'
                    filter_string_list.append(filter_string)
                else:
                    filter_string = f'{key} >= {integer_range[0]} & {key} <= {integer_range[1]}'
                    filter_string_list.append(filter_string)
            else:
                continue
        else:
            continue
    filter_query = ' & '.join(each for each in filter_string_list)
    return filter_query


def string_type_into_date(date_list: list, is_date_of_join=None):
    """
    This method used to convert a given string date into date/datetime format
    Args:
        date_list: list of input dates
        is_date_of_join: check date_of_allocation field is present or not
    Return:
        Processed dates
    """
    try:
        resultant_dates = []
        if not date_list:
            return False
        if is_date_of_join:
            resultant_dates = date_format_modifier(date_list, "%Y-%m-%d", True)
        else:
            input_dates = date_format_modifier(date_list, "%Y-%m-%d %H:%M:%S", False)
            for date_data in input_dates:
                str_date_list = str(date_data).split(" ")
                str_date = str_date_list[0] + 'T' + str_date_list[1]
                resultant_dates.append(str_date)
        return resultant_dates
    except Exception as e:
        raise Exception(e)


def date_format_modifier(date_list, date_format, is_date_of_join):
    """
    This method is to convert string dates into date format w.r.t the format given through the method arguments
    Args:
        date_list: list of input dates
        date_format: date format that we want (YYYY-MM-DD or YYYY-MM-DD H-M-S)
        is_date_of_join: the field name is date_of_joining or not
    Return:
        Dates in required format
    """
    t1 = datetime.strptime(date_list[0], date_format)
    t2 = t1
    if len(date_list) > 1:
        t2 = datetime.strptime(date_list[1], date_format)
    dates = sorted([t1, t2])
    output_dates = [dates[0], dates[1] + timedelta(seconds=1)]
    if is_date_of_join:
        output_dates = [dates[0].date(), dates[1].date() + timedelta(days=1)]
    return output_dates


def application_status_wrt_allocation_flags(job_construct, future_allocation, remaining_allocation_per, has_active_allocation,
                                            is_virtual_bench, rotation_eligible, has_future_allocation, billable_flag, application_status):
    """
    This method used to find out rr application status w.r.t allocation flags and date overlapping
    Args:
        job_construct: job start date, end date and allocation percentage details
        future_allocation: future allocation details if exits
        remaining_allocation_per: remaining allocation percentage
        has_future_allocation, is_virtual_bench, rotation_eligible, has_future_allocation: allocation flags
        billable_flag: billable flag true/false
        application_status: current application status
    Return:
        return Selected for other/actual status w.r.t allocation flags and date overlap check
    """
    status = application_status
    if rotation_eligible:
        return status
    if job_construct:
        if has_active_allocation and not is_virtual_bench and (remaining_allocation_per == 0 or
                                                               remaining_allocation_per < int(job_construct['allocPercentage']) or not billable_flag):
            status = 'Applicant selected for some other Job'
        if future_allocation and has_future_allocation:
            status = future_allocation_date_overlap_check(
                    future_allocation, job_construct['startDate'], job_construct['endDate'], status)
    return status


def future_allocation_date_overlap_check(future_allocation: dict, start_date: str, end_date: str, status: str):
    """
    This methode used to check then current job dates overlapping with future allocation
    """
    future_start_date = string_date_converter(future_allocation.get('start_date', ''))
    future_end_date = string_date_converter(future_allocation.get('end_date', ''))
    if (future_start_date <= start_date <= future_end_date) or (future_start_date <= end_date <= future_end_date) or \
            (start_date <= future_start_date <= end_date) or (start_date <= future_end_date <= end_date):
        return 'Applicant selected for some other Job'
    return status


def get_job_construct_of_current_job(date_details, allocation_details):
    """
    This method used to return construct details of current job
    Args:
        date_details: job end date and start date
        allocation_details: all present construct and allocation percentage
    Return:
        It returns active construct
    """
    job_construct = {}
    current_date = datetime.today().strftime('%Y-%m-%d')
    constructs = allocation_details['constructs']
    job_construct['startDate'] = date_details['start_date']
    job_construct['endDate'] = date_details['end_date']
    job_construct['allocPercentage'] = allocation_details['job_allocation_percent']
    for construct in constructs:
        if construct['endDate'] > current_date:
            job_construct['allocPercentage'] = construct.get('allocPercentage', 100)
    return job_construct


def candidate_current_and_future_allocations(candidate_id, elastic):
    """
    This method used for fetching current allocation and future allocation of corresponding candidate
    Args:
        candidate_id: id of corresponding candidate
        elastic: PathfinderElasticUoW
    Returns:
        current allocation details & future allocation (if have)
    """
    with elastic:
        future_allocation = {}
        current_allocation = {}
        candidate_info = elastic.elastic_repo.get_candidate_by_id(candidate_id)
        current_date = date.today().strftime('%Y-%m-%d')
        billable_flag = candidate_info['_source'].get('billable_flag', False)
        candidate_constructs = candidate_info['_source'].get('project_candidate', [])
        allocation_target = candidate_info['_source'].get('allocation_target', 100)
        remaining_allocation = allocation_target
        if candidate_constructs:
            for construct in candidate_constructs:
                if (construct.get('end_date') >= current_date) and (current_date >= construct.get('start_date')):
                    current_allocation = construct
                    remaining_allocation = int(allocation_target) - int(construct.get('allocation_percentage'))
                elif construct.get('start_date') > current_date:
                    future_allocation = construct
        return current_allocation, future_allocation, allocation_target, remaining_allocation, billable_flag


def candidate_eligibility_details(candidate_id: str, uow: PathfinderSQLUoW):
    """
    This method used to fetch candidate eligibility details
    Args:
        candidate_id: candidate id
        uow: PathfinderSQLUoW
    Returns:
        candidate eligibility info
    """
    with uow:
        candidate_eligibility = uow.session.execute(
            "SELECT has_active_allocation, has_future_allocation, is_virtual_bench, "
            "is_rotation_eligible FROM candidate_allocation WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)).first()
        if not candidate_eligibility:
            return False, False, False, False
        return candidate_eligibility['has_active_allocation'], candidate_eligibility['has_future_allocation'], \
            candidate_eligibility['is_virtual_bench'], candidate_eligibility['is_rotation_eligible']


def list_interested_jobs_and_check_availability(candidate_id: str, uow: PathfinderSQLUoW,
                                                rules_services: RulesController, tenant_id: str):
    """
    This method is used for fetching interested jobs and check it is availability of applying of corresponding candidate
    Args:
        candidate_id: candidate id
        uow : Pathfinder SQL UoW
        rules_services: rules engine service
        tenant_id: tenant id
    """
    with uow:
        tenants = app.config['ETC'].get('tenants_require_feedback_loop', []) if app.config['APP_MODE'] != 'dev' \
                    else eval(app.config['ETC'].get('tenants_require_feedback_loop', []))
        final_result = []
        interested_jobs, interested_jobs_ids = get_interested_jobs_by_candidate_id(candidate_id, uow)

        # Fetching bookmarked jobs
        fetch_bookmark = list(uow.session.execute(
            "SELECT CAST(id AS VARCHAR) AS bookmark_id, job_id from bookmark where candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        bookmarked_jobs = {}
        if len(fetch_bookmark) > 0:
            for bookmark in fetch_bookmark:
                bookmarked_jobs[str(bookmark[1])] = {'bookmarked': True, 'bookmark_id': bookmark[0]}

        if interested_jobs:
            # Rules engine call for check the job is available or not
            rules_engine_job_response_list = rules_services.get_filtered_jobs_list_for_recommendation(
                interested_jobs_ids,
                candidate_id=candidate_id,
                results_size=len(interested_jobs_ids),
                source_fields=[],
                tenant_id=tenant_id
            )
            if isinstance(rules_engine_job_response_list, dict) and \
                    rules_engine_job_response_list['response'] is False:
                raise TdpException(TEM.RULES_APPLICATION_FAILURE, TEC.RULES_APPLICATION_FAILURE)

            for job in interested_jobs:
                applicants = uow.session.execute(
                    "SELECT count(job_id) AS applicants_count FROM applications WHERE job_id = :job_id",
                    dict(job_id=job['job_id'])
                ).first()

                if applicants is None:
                    applicants_count = 0
                else:
                    applicants_count = applicants.applicants_count

                if job['job_id'] in bookmarked_jobs.keys():
                    bookmarked = bookmarked_jobs[job['job_id']]['bookmarked']
                    bookmark_id = bookmarked_jobs[job['job_id']]['bookmark_id']
                else:
                    bookmarked = None
                    bookmark_id = None

                # Card details
                temp = {'job_id': job['job_id'],
                        'card_details': {
                            'job_title': job['job_title'],
                            'applicants_count': applicants_count,
                            'city': job['city'],
                            'country': job['country'],
                            'account_name': job['account_name'],
                            'project_name': job['project_name'],
                            'open_positions': job['open_positions'],
                            'applied_on': str(job['applied_on']),
                            "application_status": 'expressed_intereset',
                            "bookmarked": bookmarked,
                            "bookmark_id": bookmark_id,
                            'rejection_reason': job['rejection_reason'],
                            'reason': job.get('reason'),
                            'posted_date': str(job['posted_date'])
                            },
                        'apply_interested_job': False
                        }
                for response in rules_engine_job_response_list['results']:
                    if response['job_id'] == temp['job_id']:
                        temp['apply_interested_job'] = response.get('can_apply', True)
                if reqparse.request.headers.get('TENANT-ID') in tenants:
                    application_status = interested_job_application_status(job, candidate_id, interested_jobs_ids, uow)
                    if application_status is not None:
                        temp['card_details']['application_status'] = application_status
                if temp['card_details']['application_status'] in \
                        ['Job Expired - Inactive', 'Job Cancelled - Inactive', 'Job Fulfilled and Closed']:
                    temp['apply_interested_job'] = False
                final_result.append(temp)
        final_result = sorted(
            final_result,
            key=lambda item: (
                item['card_details']['applied_on'] is not None,
                item['card_details']['applied_on']
            ),
            reverse=True
        )
        return final_result


def get_interested_jobs_by_candidate_id(candidate_id: str, uow: PathfinderSQLUoW):
    """
       This method is used for listing interested jobs of corresponding candidate
       Args:
           candidate_id: candidate id
           uow : Pathfinder SQL UoW
       Returns:
           all interested jobs and all interested jobs id
   """
    with uow:
        applied_jobs = list(uow.session.execute(
            """SELECT job_id FROM applications WHERE candidate_id = :candidate_id
            UNION
            SELECT job_id FROM candidate_application_custom WHERE
            candidate_id = :candidate_id
            """,
            dict(candidate_id=candidate_id)
        ))
        applied_job_ids = []
        for r in applied_jobs:
            r = dict(r)
            applied_job_ids.append(r.get('job_id'))

        interested_jobs = []
        interested_jobs_ids = []
        interested_jobs_list = list(uow.session.execute(
            "SELECT jb.job_id,jb.posted_date as posted_date, jb.title as job_title, loc.city, loc.country,"
            "acc.account_name, "
            "prj.name as project_name, jb.open_positions, ap.application_status,ap.rejection_reason,ap.iwo_status,"
            "ap.reason, "
            " ap.applied_on AS applied_on FROM job jb"
            " Left Outer JOIN location loc ON jb.location_id=loc.id Left Outer JOIN account acc ON"
            " jb.account_id=acc.id Left Outer JOIN project_job prj ON"
            " jb.project_id=prj.id  Left Outer JOIN ("
            " select candidate_id, job_id, 'expressed_intereset' as application_status,"
            " null as rejection_reason,applied_on, null as iwo_status, null as reason from express_interest"
            " WHERE candidate_id=:candidate_id) ap"
            " on jb.job_id = ap.job_id WHERE candidate_id = :candidate_id",
            dict(candidate_id=candidate_id)
        ))
        if interested_jobs_list is not None:
            for job in interested_jobs_list:
                job = dict(job)
                if job.get('job_id') in applied_job_ids:
                    continue
                interested_jobs_ids.append(job.get('job_id'))
                interested_jobs.append(job)
        return interested_jobs, interested_jobs_ids


def interested_job_application_status(job: dict, candidate_id: str, interested_job_ids: list, uow: PathfinderSQLUoW):
    """
    This method used for taking the application status of current job
    """
    with uow:
        application_status = None
        job_date_info = uow.session.execute(
                "SELECT start_date, end_date, demand_status FROM job WHERE job_id = :job_id",
                dict(job_id=job['job_id'])
            ).first()
        if job_date_info:
            current_date = date.today()
            if current_date > job_date_info['end_date']:
                application_status = 'Job Expired - Inactive'
            else:
                if (job_date_info['demand_status']).lower() == 'close' or (job_date_info['demand_status']).lower() == 'cancelled':
                    application_status = 'Job Cancelled - Inactive'
        fulfilled_job = uow.session.execute(
            "SELECT job_id, candidate_id FROM job_custom WHERE job_id IN "
            "(select job_id from job where demand_status IN :demand_status AND job_id = :job_id)",
            dict(demand_status=('fulfilled', 'Fulfilled'), job_id=job['job_id'])
        ).first()
        if fulfilled_job:
            if fulfilled_job['job_id'] in interested_job_ids and fulfilled_job['candidate_id'] != candidate_id:
                application_status = 'Job Fulfilled and Closed'
        return application_status

