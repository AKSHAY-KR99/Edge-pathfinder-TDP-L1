# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form
from typing import List, Union, Dict

import pytz
import hashlib
import rollbar
from datetime import datetime
from flask import request
from elasticsearch7 import ElasticsearchException

from domain.entities.job import Job
from domain.entities.skill import Skill, DeleteCandidateSkill
from domain.events import pathfinder_events
from domain.entities.bookmark import Bookmark
from domain.entities.education import Education, DeleteCandidateEducation
from domain.commands import pathfinder_commands
from domain.entities.project_job import ProjectJob
from domain.entities.certificate import Certificate, DeleteCandidateCert
from domain.entities.job_feedback import JobFeedback
from domain.entities.visa_details import VisaDetails, DeleteCandidateVisa
from domain.entities.applications import Applications
from domain.entities.skill_feedback import SkillFeedback
from domain.entities.specialization import Specialization
from domain.entities.social_profiles import SocialProfiles
from domain.entities.work_experience import WorkExperience, DeleteCandidateWorkExp
from domain.entities.role_preferences import RolePreferences
from domain.entities.express_interest import ExpressInterest
from domain.entities.project_candidate import ProjectCandidate, DeleteCandidateProject
from domain.entities.grade_preferences import GradePreferences
from domain.entities.skill_preferences import SkillPreferences
from domain.entities.title_preferences import TitlePreferences
from domain.entities.candidate_courses import CandidateCourses
from domain.entities.manager_preferences import ManagerPreferences
from domain.entities.account_preferences import AccountPreferences
from domain.entities.bookmark_career_path import BookmarkCareerPath
from domain.entities.function_preferences import FunctionPreferences
from domain.entities.location_preferences import LocationPreferences
from domain.entities.express_interest_role import ExpressInterestRole
from domain.entities.candidate_role_skills import CandidateRoleSkills
from domain.entities.specialization_skills import SpecializationSkills
from domain.entities.specialization_feedback import SpecializationFeedback
from domain.entities.candidate_applicable_title import CandidateApplicableTitle
from domain.entities.candidate_applicable_domain import CandidateApplicableDomain
from domain.entities.candidate_interested_skills import CandidateInterestedSkills
from routes import auth
from service_layer.exceptions.tdp_error import TdpErrorMessage, TdpErrorCode
from service_layer.exceptions.tdp_exceptions import ElasticError, TdpException
from domain.models.pathfinder import PathfinderCandidate, PathfinderCandidatePreferences, Candidate, PathfinderJob
from service_layer.services import auth_service, pathfinder_service
from service_layer.services.entity_service import EntityService
from service_layer.uow.abstract_uow.pathfinder_uow import PathfinderUoW
from service_layer.uow.abstract_uow.elastic_uow import ElasticUoW
from service_layer.uow.abstract_uow.queue_uow import QueueUoW
from service_layer.uow.sql_uow.pathfinder_sql_uow import PathfinderSQLUoW
from infrastructure.adapters.sql.constants import DbTables, DbColumns

tz = pytz.timezone('Asia/Kolkata')


def add_candidate(cmd: pathfinder_commands.CreateCandidate, uow: PathfinderUoW, elastic: ElasticUoW):
    with uow:
        candidate = PathfinderCandidate(
            Candidate(
                cmd.candidate_id,
                cmd.first_name,
                cmd.last_name,
                cmd.email,
                cmd.title,
                cmd.date_of_joining,
                cmd.subsidiary_id,
                cmd.role_id,
                cmd.location_id,
                cmd.function,
                cmd.line_manager_id,
                cmd.picture_url,
                cmd.resume_url,
                cmd.grade_id,
                cmd.sub_grade_id,
                cmd.linkedin,
                cmd.twitter,
                cmd.stackoverflow,
                cmd.github,
                cmd.new_user,
                cmd.resume_ext,
                cmd.total_exp,
                cmd.applying_jobs,
                cmd.employment_type,
                None,
                None
            )
        )
        uow.pathfinder.insert_candidate(
            candidate
        )
        candidate.tenant_id = cmd.tenant_id
        candidate.client_id = cmd.client_id
        user = candidate.create_user()
        auth_service.create_user(user, auth.message_bus)
        candidate.upsert_elastic()
        uow.commit()


def update_ingestion_candidate(cmd: pathfinder_commands.UpdateIngestionCandidate, uow: PathfinderUoW):
    with uow:
        candidate = PathfinderCandidate(
            Candidate(
                cmd.candidate_id,
                cmd.first_name,
                cmd.last_name,
                cmd.email,
                cmd.title,
                cmd.date_of_joining,
                cmd.subsidiary_id,
                cmd.role_id,
                cmd.location_id,
                cmd.function,
                cmd.line_manager_id,
                cmd.picture_url,
                cmd.resume_url,
                cmd.grade_id,
                cmd.sub_grade_id,
                cmd.linkedin,
                cmd.twitter,
                cmd.stackoverflow,
                cmd.github,
                cmd.new_user,
                cmd.resume_ext,
                cmd.total_exp,
                cmd.applying_jobs,
                cmd.employment_type,
                datetime.now(tz),
                cmd.walkthrough_required,
                resume_size = cmd.resume_size,
                resume_uploaded_name = cmd.resume_uploaded_name,
                resume_uploaded_date = cmd.resume_uploaded_date
            )
        )
        uow.pathfinder.update_candidate_by_id(cmd.candidate_id, candidate)
        uow.pathfinder.update_profile_timestamp(cmd.candidate_id)

        user = candidate.update_user()
        auth_service.update_user(user, auth.message_bus)
        candidate.upsert_elastic()
        uow.commit()


def update_candidate(cmd: pathfinder_commands.UpdateCandidate, uow: PathfinderUoW):
    with uow:
        candidate = PathfinderCandidate(
            Candidate(
                cmd.candidate_id,
                cmd.first_name,
                cmd.last_name,
                cmd.email,
                cmd.title,
                cmd.date_of_joining,
                cmd.subsidiary_id,
                cmd.role_id,
                cmd.location_id,
                cmd.function,
                cmd.line_manager_id,
                cmd.picture_url,
                cmd.resume_url,
                cmd.grade_id,
                cmd.sub_grade_id,
                cmd.linkedin,
                cmd.twitter,
                cmd.stackoverflow,
                cmd.github,
                cmd.new_user,
                cmd.resume_ext,
                cmd.total_exp,
                cmd.applying_jobs,
                cmd.employment_type,
                datetime.now(tz),
                cmd.walkthrough_required,
                resume_size = cmd.resume_size,
                resume_uploaded_name = cmd.resume_uploaded_name,
                resume_uploaded_date = cmd.resume_uploaded_date
            )
        )
        uow.pathfinder.update_candidate_by_id(cmd.candidate_id, candidate)
        uow.pathfinder.update_profile_timestamp(cmd.candidate_id)

        user = candidate.update_user()
        auth_service.update_user(user, auth.message_bus)
        candidate.upsert_elastic()
        uow.commit()


def upsert_candidate_in_elastic_event(event: pathfinder_events.UpsertCandidateOnElastic, uow: PathfinderSQLUoW,
                                      elastic: ElasticUoW):
    try:
        with uow:
            candidate_dict = event.__dict__
            candidate_dict['location'] = None
            candidate_dict['grade_details'] = None
            candidate_dict['sub_grade_details'] = None
            candidate_dict['role'] = None
            candidate_dict['certificate'] = []
            candidate_dict['education'] = []
            candidate_dict['work_experience'] = []
            candidate_dict['visa_details'] = []
            candidate_dict['skills'] = []
            candidate_dict['projects'] = []

            location = EntityService.get_location_by_id(candidate_dict['location_id'], uow)
            if location:
                candidate_dict['location'] = {
                    'city': location.city,
                    'state': location.state,
                    'country': location.country,
                    'post_code': location.post_code,
                    'time_zone': location.time_zone,
                    'campus': location.campus
                }
            grade = EntityService.get_grade_by_id(candidate_dict['grade_id'], uow)
            if grade:
                candidate_dict['grade_details'] = {
                    'grade_code': grade.grade_code,
                    'grade_description': grade.grade_description,
                    'grade_level': grade.level
                }

            sub_grade = EntityService.get_sub_grade_by_id(candidate_dict['sub_grade_id'], uow)
            if sub_grade:
                candidate_dict['sub_grade_details'] = {
                    'sub_grade_code': sub_grade.sub_grade_code,
                    'sub_grade_description': sub_grade.sub_grade_description,
                    'level': sub_grade.level
                }
            certificates = EntityService.get_certificate_by_candidate_id(candidate_dict['candidate_id'], uow)
            if certificates:
                for _certificate in certificates:
                    candidate_dict['certificate'].append({
                        'title': _certificate.title,
                        'certificate_id': _certificate.certificate_id,
                        'skills': _certificate.skills,
                        'certificate_url': _certificate.certificate_url,
                        'image_url': _certificate.image_url,
                        'valid_from': _certificate.valid_from,
                        'valid_to': _certificate.valid_to,
                        'issued_by': _certificate.issued_by,
                        'expires': _certificate.expires,
                        'file_name': _certificate.file_name
                    })
            educations = EntityService.get_education_by_candidate_id(candidate_dict['candidate_id'], uow)
            if educations:
                for _education in educations:
                    candidate_dict['education'].append({
                        'institute': _education.institute,
                        'course': _education.course,
                        'start_date': _education.start_date,
                        'end_date': _education.end_date,
                        'location_id': _education.location_id,
                        'score': _education.score,
                        'studying': _education.studying
                    })
            work_experience = EntityService.get_work_experience_by_candidate_id(candidate_dict['candidate_id'], uow)
            if work_experience:
                for _exp in work_experience:
                    candidate_dict['work_experience'].append({
                        'title': _exp.title,
                        'start_date': _exp.start_date,
                        'end_date': _exp.end_date,
                        'company': _exp.company,
                        'employment_type': _exp.employment_type,
                        'location_id': _exp.location_id,
                        'responsibilities': _exp.responsibilities
                    })
            visa_details = EntityService.get_visa_details_by_candidate_id(candidate_dict['candidate_id'], uow)
            if visa_details:
                for visa in visa_details:
                    candidate_dict['visa_details'].append({
                        'visa_type': visa.visa_type,
                        'country': visa.country,
                        'valid_from': visa.valid_from,
                        'valid_till': visa.valid_till
                    })
            skills = EntityService.get_skill_by_candidate_id(candidate_dict['candidate_id'], uow)
            if skills:
                for skill in skills:
                    candidate_dict['skills'].append({
                        'name': skill.name,
                        'skill_type': skill.skill_type,
                        'proficiency': skill.proficiency,
                        'experience_in_years': skill.experience_in_years,
                        'experience_in_months': skill.experience_in_months,
                        'last_used_year': skill.last_used_year,
                        'last_used_month': skill.last_used_month
                    })
            role = EntityService.get_role_by_id(candidate_dict['role_id'], uow)
            if role:
                candidate_dict['role'] = {
                    'role_id': role.role_id,
                    'role_name': role.role_name,
                }
            candidate_dict['update_time'] =  datetime.now()

            # PF-2956
            projects = EntityService.get_project_details_by_candidate_id(candidate_dict['candidate_id'], uow)
            if projects:
                for project in projects:
                    candidate_dict['projects'].append({
                        'project_name': project.project_name,
                        'project_id': project.project_id,
                        'assignment_start_date': project.assignment_start_date,
                        'assignment_end_date': project.assignment_end_date,
                        'responsibilities': project.responsibilities,
                        'is_current_employee': project.is_current_employee,
                        'skills': project.skills,
                        'allocation_percentage': project.allocation_percentage,
                        'cand_proj_id': project.cand_proj_id,
                        'is_company_project': project.is_company_project
                    })
        with elastic:
            elastic.elastic_repo.upsert_candidate(candidate_dict, candidate_dict['candidate_id'])
    except Exception as ex:
        rollbar.report_exc_info()
        raise TdpException(TdpErrorMessage.CANDIDATE_UPSERT_FAILED, TdpErrorCode.CANDIDATE_UPSERT_FAILED)


def upsert_skill(cmd: pathfinder_commands.UpsertSkill, uow: PathfinderUoW, queue_conn: QueueUoW):
    with uow:
        skill = Skill(
            cmd.name,
            cmd.skill_type,
            cmd.proficiency,
            cmd.candidate_id,
            cmd.experience_in_years,
            cmd.experience_in_months,
            cmd.last_used_month,
            cmd.last_used_year,
            cmd.cand_skill_id
        )
        uow.pathfinder.upsert_skill(
            skill
        )
        skill.update_candidate_profile_timestamp()
        skill.upsert_elastic()
        uow.commit()
        payload = cmd.__dict__
        with queue_conn:
            if queue_conn.tenant_id is not None:
                payload['TENANT-ID'] = queue_conn.tenant_id
                queue_conn.queue_repo.publish_skill_update_task(payload)


def update_skill(cmd: pathfinder_commands.UpdateSkill, uow: PathfinderUoW, queue_conn: QueueUoW):
    with uow:
        skill = Skill(
            cmd.name,
            cmd.skill_type,
            cmd.proficiency,
            cmd.candidate_id,
            cmd.experience_in_years,
            cmd.experience_in_months,
            cmd.last_used_month,
            cmd.last_used_year,
            cmd.cand_skill_id
        )
        uow.pathfinder.update_skill(cmd.id, skill)
        skill.update_candidate_profile_timestamp()
        if not cmd.cand_skill_id:
            skill.upsert_elastic()
        else:
            skill.update_elastic()
        uow.commit()
        payload = cmd.__dict__
        with queue_conn:
            if queue_conn.tenant_id is not None:
                payload['TENANT-ID'] = queue_conn.tenant_id
                queue_conn.queue_repo.publish_skill_update_task(payload)


def delete_skill(cmd: pathfinder_commands.DeleteSkill, uow: PathfinderUoW, queue_conn: QueueUoW):
    with uow:
        payload = cmd.__dict__
        skill_detail = payload['skill_details']
        uow.pathfinder.delete_skill(cmd.id)
        if skill_detail is not None:
            payload["skill_name"] = skill_detail[0]
            payload["skill_type"] = skill_detail[1]
            payload["candidate_id"] = skill_detail[2]
            payload["method"] = "delete"
        del payload['skill_details']
        if queue_conn:
            with queue_conn:
                if queue_conn.tenant_id is not None:
                    payload['TENANT-ID'] = queue_conn.tenant_id
                    queue_conn.queue_repo.publish_skill_delete_task(payload)

        uow.commit()


def upsert_application_ingestion(cmd: pathfinder_commands.UpsertApplicationsIngestion, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.upsert_applications(
            Applications(
                cmd.job_id,
                cmd.candidate_id,
                cmd.application_status,
                cmd.rejection_reason,
                cmd.applied_on
            )
        )
        uow.commit()
        return True


def add_applications(cmd: pathfinder_commands.CreateApplications, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.add_applications(
            Applications(
                cmd.job_id,
                cmd.candidate_id,
                'applied',
                None,
                datetime.now()
            )
        )
        uow.commit()
        return True


def add_application_in_elastic_event(event: pathfinder_events.UpsertJobOnElastic, uow: PathfinderSQLUoW,
                                     elastic: ElasticUoW
                                     ):
    pass


def withdraw_applications(cmd: pathfinder_commands.WithdrawApplication, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.withdraw_applications(
            Applications(
                cmd.job_id,
                cmd.candidate_id,
                'withdraw',
                None,
                cmd.applied_on
            )
        )
        uow.commit()


def upsert_candidate_project(cmd: pathfinder_commands.UpsertCandidateProject, uow: PathfinderUoW, queue_conn: QueueUoW):
    with uow:
        project = ProjectCandidate(
            cmd.candidate_id,
            cmd.project_name,
            cmd.project_id,
            cmd.assignment_start_date,
            cmd.assignment_end_date,
            cmd.responsibilities,
            cmd.is_current_employee,
            cmd.skills,
            cmd.role_id,
            cmd.account_id,
            cmd.allocation_percentage,
            cmd.members,
            cmd.cand_proj_id,
            cmd.parsed_role_name,
            cmd.is_company_project
        )
        uow.pathfinder.upsert_candidate_project(project)
        project.upsert_elastic()
        payload = cmd.__dict__
        if payload['account_id'] is not None:
            account_name = uow.session.execute("SELECT account_name from account WHERE id = :account_id",
                                               dict(account_id=payload['account_id'])
                                               ).first()
            payload["account_name"] = account_name[0]
        if payload['role_id'] is not None:
            role_name = uow.session.execute("SELECT role_name from role WHERE id = :role_id",
                                            dict(role_id=payload['role_id'])
                                            ).first()
            payload["role_name"] = role_name[0]
        with queue_conn:
            if queue_conn.tenant_id is not None:
                payload['TENANT-ID'] = queue_conn.tenant_id
                queue_conn.queue_repo.publish_project_update_task(payload)
        uow.commit()


def update_candidate_project(cmd: pathfinder_commands.UpdateCandidateProject, uow: PathfinderUoW, queue_conn: QueueUoW):
    with uow:
        if cmd.members is None:
            members = []
        else:
            members = cmd.members
        project_candidate = ProjectCandidate(
            cmd.candidate_id,
            cmd.project_name,
            cmd.project_id,
            cmd.assignment_start_date,
            cmd.assignment_end_date,
            cmd.responsibilities,
            cmd.is_current_employee,
            cmd.skills,
            cmd.role_id,
            cmd.account_id,
            cmd.allocation_percentage,
            members,
            cmd.cand_proj_id,
            cmd.parsed_role_name,
            cmd.is_company_project
        )
        uow.pathfinder.update_candidate_project(cmd.id, project_candidate)
        project_candidate.update_candidate_profile_timestamp()
        if not cmd.cand_proj_id:
            project_candidate.upsert_elastic()
        else:
            project_candidate.update_elastic()
        payload = cmd.__dict__
        if payload['account_id'] is not None:
            account_name = uow.session.execute(
                "SELECT account_name from account WHERE id = :account_id", dict(account_id=payload['account_id'])
            ).first()
            if account_name is not None:
                payload["account_name"] = account_name.account_name
            else:
                payload['account_name'] = ''
        if payload['role_id'] is not None:
            role_name = uow.session.execute(
                "SELECT role_name from role WHERE id = :role_id", dict(role_id=payload['role_id'])
            ).first()
            if role_name is not None:
                payload["role_name"] = role_name.role_name
            else:
                payload["role_name"] = ''
        with queue_conn:
            if queue_conn.tenant_id is not None:
                payload['TENANT-ID'] = queue_conn.tenant_id
                queue_conn.queue_repo.publish_project_update_task(payload)
        uow.commit()


def upsert_candidate_certificate(
        cmd: pathfinder_commands.UpsertCandidateCertificate, uow: PathfinderUoW, queue_conn: QueueUoW
):
    with uow:
        if cmd.extension_type is not None and cmd.extension_type != '':
            image_url = str(cmd.image_url).replace('-', '') + '_cert.' + str(cmd.extension_type).replace('.', '')
        else:
            image_url = cmd.image_url

        certificate = Certificate(
            cmd.title,
            cmd.certificate_id,
            cmd.skills,
            cmd.certificate_url,
            image_url,
            cmd.valid_from,
            cmd.valid_to,
            cmd.issued_by,
            cmd.candidate_id,
            cmd.expires,
            cmd.file_name,
            cmd.cand_cert_id
        )
        if cmd.image_url is not None:
            uow.pathfinder.update_candidate_certificate(cmd.image_url, certificate)
        else:
            uow.pathfinder.upsert_candidate_certificate(certificate)

        certificate.update_candidate_profile_timestamp()
        certificate.upsert_elastic()
        uow.commit()
        payload = cmd.__dict__
        with queue_conn:
            if queue_conn.tenant_id is not None:
                payload['TENANT-ID'] = queue_conn.tenant_id
                queue_conn.queue_repo.publish_certificate_update_task(payload)


def update_candidate_certificate(
        cmd: pathfinder_commands.UpdateCandidateCertificate, uow: PathfinderUoW, queue_conn: QueueUoW
):
    with uow:
        if cmd.extension_type is not None and cmd.extension_type != '':
            image_url = str(cmd.id).replace('-', '') + '_cert.' + str(cmd.extension_type).replace('.', '')
        else:
            image_url = cmd.image_url

        certificate = Certificate(
            cmd.title,
            cmd.certificate_id,
            cmd.skills,
            cmd.certificate_url,
            image_url,
            cmd.valid_from,
            cmd.valid_to,
            cmd.issued_by,
            cmd.candidate_id,
            cmd.expires,
            cmd.file_name,
            cmd.cand_cert_id
        )
        uow.pathfinder.update_candidate_certificate(cmd.id, certificate)
        certificate.update_candidate_profile_timestamp()
        if not cmd.cand_cert_id:
            certificate.upsert_elastic()
        else:
            certificate.update_elastic()
        uow.commit()
        payload = cmd.__dict__
        with queue_conn:
            if queue_conn.tenant_id is not None:
                payload['TENANT-ID'] = queue_conn.tenant_id
                queue_conn.queue_repo.publish_certificate_update_task(payload)


def delete_candidate_certificate(cmd: pathfinder_commands.DeleteCandidateCertificate, uow: PathfinderUoW,
                                 queue_conn: QueueUoW):
    with uow:
        payload = cmd.__dict__
        certificate_detail = payload['certificate_details']
        uow.pathfinder.delete_candidate_certificate(cmd.id)

        if certificate_detail is not None:
            payload["candidate_id"] = certificate_detail[0]
            payload["title"] = certificate_detail[1]
            payload["method"] = "delete"
        del payload['certificate_details']
        with queue_conn:
            if queue_conn.tenant_id is not None:
                payload['TENANT-ID'] = queue_conn.tenant_id
                queue_conn.queue_repo.publish_certificate_delete_task(payload)
        uow.commit()


def upsert_education(cmd: pathfinder_commands.UpsertEducation, uow: PathfinderUoW):
    with uow:
        education = Education(
            cmd.candidate_id,
            cmd.institute,
            cmd.course,
            cmd.start_date,
            cmd.end_date,
            cmd.location_id,
            cmd.score,
            cmd.studying,
            cmd.cand_education_id
        )
        uow.pathfinder.upsert_education(
            education
        )
        education.update_candidate_profile_timestamp()
        education.upsert_elastic()
        uow.commit()


def update_education(cmd: pathfinder_commands.UpdateEducation, uow: PathfinderUoW):
    with uow:
        education = Education(
            cmd.candidate_id,
            cmd.institute,
            cmd.course,
            cmd.start_date,
            cmd.end_date,
            cmd.location_id,
            cmd.score,
            cmd.studying,
            cmd.cand_education_id
        )
        uow.pathfinder.update_education(cmd.id, education)
        if cmd.cand_education_id:
            education.update_elastic()
        education.update_candidate_profile_timestamp()
        uow.commit()


def delete_education(cmd: pathfinder_commands.DeleteEducation, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.delete_education(cmd.id)
        uow.commit()


def upsert_work_experience(cmd: pathfinder_commands.UpsertWorkExperience, uow: PathfinderUoW, queue_conn: QueueUoW):
    with uow:
        work_experience = WorkExperience(
            cmd.candidate_id,
            cmd.title,
            cmd.start_date,
            cmd.end_date,
            cmd.company,
            cmd.employment_type,
            cmd.location_id,
            cmd.responsibilities,
            cmd.current_working_status,
            cmd.cand_work_exp_id
        )
        uow.pathfinder.upsert_work_experience(
            work_experience
        )
        work_experience.update_candidate_profile_timestamp()
        work_experience.upsert_elastic()
        uow.commit()
        payload = cmd.__dict__
        with queue_conn:
            if queue_conn.tenant_id is not None:
                payload['TENANT-ID'] = queue_conn.tenant_id
                queue_conn.queue_repo.publish_work_exp_update_task(payload)


def update_work_experience(cmd: pathfinder_commands.UpdateWorkExperience, uow: PathfinderUoW, queue_conn: QueueUoW):
    with uow:
        work_experience = WorkExperience(
            cmd.candidate_id,
            cmd.title,
            cmd.start_date,
            cmd.end_date,
            cmd.company,
            cmd.employment_type,
            cmd.location_id,
            cmd.responsibilities,
            cmd.current_working_status,
            cmd.cand_work_exp_id
        )
        uow.pathfinder.update_work_experience(cmd.id, work_experience)
        work_experience.update_candidate_profile_timestamp()
        if not cmd.cand_work_exp_id:
            work_experience.upsert_elastic()
        else:
            work_experience.update_elastic()
        uow.commit()
        payload = cmd.__dict__
        with queue_conn:
            if queue_conn.tenant_id is not None:
                payload['TENANT-ID'] = queue_conn.tenant_id
                queue_conn.queue_repo.publish_work_exp_update_task(payload)


def delete_work_experience(cmd: pathfinder_commands.DeleteWorkExperience, uow: PathfinderUoW, queue_conn: QueueUoW):
    with uow:
        payload = cmd.__dict__
        work_ex_detail = payload['work_experience_details']
        uow.pathfinder.delete_work_experience(cmd.id)
        if work_ex_detail is not None:
            payload["candidate_id"] = work_ex_detail[0]
            payload["work_experience"] = work_ex_detail[1]
            payload["method"] = "delete"
        del payload['work_experience_details']
        with queue_conn:
            if queue_conn.tenant_id is not None:
                payload['TENANT-ID'] = queue_conn.tenant_id
                queue_conn.queue_repo.publish_work_exp_delete_task(payload)

        uow.commit()


def upsert_preferences(cmd: pathfinder_commands.UpsertPreferences, uow: PathfinderUoW, queue_conn: QueueUoW):
    with uow:
        accounts = []
        functions = []
        grades = []
        locations = []
        managers = []
        skills = []
        roles = []
        titles = []
        for account_id in cmd.accounts:
            accounts.append(
                AccountPreferences(
                    cmd.candidate_id,
                    account_id
                )
            )
        for function_id in cmd.functions:
            functions.append(
                FunctionPreferences(
                    cmd.candidate_id,
                    function_id
                )
            )
        for grade_id in cmd.grades:
            grades.append(
                GradePreferences(
                    cmd.candidate_id,
                    grade_id
                )
            )
        for location_id in cmd.locations:
            locations.append(
                LocationPreferences(
                    cmd.candidate_id,
                    location_id
                )
            )
        for manager_id in cmd.managers:
            managers.append(
                ManagerPreferences(
                    cmd.candidate_id,
                    manager_id
                )
            )
        for skill_name in cmd.skills:
            skills.append(
                SkillPreferences(
                    cmd.candidate_id,
                    skill_name
                )
            )
        for role_id in cmd.roles:
            roles.append(
                RolePreferences(
                    cmd.candidate_id,
                    role_id
                )
            )
        for title in cmd.titles:
            titles.append(
                TitlePreferences(
                    cmd.candidate_id,
                    title
                )
            )
        preferences = PathfinderCandidatePreferences(
                cmd.candidate_id,
                accounts,
                functions,
                grades,
                locations,
                managers,
                skills,
                roles,
                titles
            )
        uow.pathfinder.upsert_preferences(preferences)
        preferences.update_candidate_profile_timestamp()
        uow.commit()
    # Passing preference update to DS entities
    with queue_conn:
        if queue_conn.tenant_id is not None:
            payload = request.get_json()
            if payload.get('event_payload'):
                preferences_payload = payload['event_payload']
                preferences_payload['candidate_id'] = payload.get('candidate_id')
            else:
                preferences_payload = pathfinder_service.prepare_preference_event_payload(payload)
                preferences_payload['candidate_id'] = payload.get('candidate_id')
            preferences_payload['TENANT-ID'] = queue_conn.tenant_id
            queue_conn.queue_repo.publish_preference_update_task(preferences_payload)


def create_specialization(cmd: pathfinder_commands.CreateSpecialization, uow: PathfinderUoW):
    with uow:
        specialization_skills = []
        for specialization_skill in cmd.specialization_skills:
            specialization_skills.append(SpecializationSkills(
                specialization_skill['skill_name'],
                specialization_skill['skill_type'],
                specialization_skill['skill_proficiency']
            ))
        if cmd.id is None:
            uow.pathfinder.create_specialization(
                Specialization(
                    cmd.candidate_id,
                    cmd.specialization_name,
                    cmd.specialization_reason,
                    cmd.specialization_interest,
                    cmd.active
                ),
                specialization_skills
            )
        else:
            uow.pathfinder.update_specialization(cmd.id, Specialization(
                cmd.candidate_id,
                cmd.specialization_name,
                cmd.specialization_reason,
                cmd.specialization_interest,
                cmd.active
            ),
                                                 specialization_skills
                                                 )
        uow.commit()


def update_specialization(cmd: pathfinder_commands.UpdateSpecialization, uow: PathfinderUoW):
    with uow:
        specialization_skills = []
        for specialization_skill in cmd.specialization_skills:
            specialization_skills.append(SpecializationSkills(
                specialization_skill['skill_name'],
                specialization_skill['skill_type'],
                specialization_skill['skill_proficiency']
            ))
        uow.pathfinder.update_specialization(cmd.id, Specialization(
            cmd.candidate_id,
            cmd.specialization_name,
            cmd.specialization_reason,
            cmd.specialization_interest,
            cmd.active
        ),
                                             specialization_skills
                                             )
        uow.commit()


def upsert_visa_details(cmd: pathfinder_commands.UpsertVisaDetails, uow: PathfinderUoW):
    with uow:
        visa_details = VisaDetails(
            cmd.candidate_id,
            cmd.visa_type,
            cmd.country,
            cmd.valid_from,
            cmd.valid_till,
            cmd.cand_visa_id
        )
        uow.pathfinder.upsert_visa_details(
            visa_details
        )
        visa_details.update_candidate_profile_timestamp()
        visa_details.upsert_elastic()
        uow.commit()


def delete_candidate_visa(cmd: pathfinder_commands.DeleteCandidateVisa, uow:PathfinderUoW):
    """
    Delete the candidate visa record in postgres and elastic on the basis of the unique identifier
    """
    with uow:
        candidate = EntityService.get_cand_id_using_unique_ident(DbTables.CANDIDATE_VISA, DbColumns.CAND_VISA_ID,
                                                                 cmd.cand_visa_id, uow)
        delete_cand_visa = DeleteCandidateVisa(cmd.cand_visa_id, candidate.candidate_id)
        uow.pathfinder.delete_candidate_visa(delete_cand_visa)
        uow.commit()
        delete_cand_visa.delete_cand_visa_on_elastic()


def delete_candidate_cert(cmd: pathfinder_commands.DeleteCandidateCert, uow: PathfinderUoW):
    """
    Delete the candidate cert record in postgres and elastic on the basis of the unique identifier
    """
    with uow:
        candidate = EntityService.get_cand_id_using_unique_ident(DbTables.CANDIDATE_CERTIFICATE,
                                                                 DbColumns.CAND_CERT_ID,
                                                                 cmd.cand_cert_id, uow)
        delete_cand_cert = DeleteCandidateCert(cmd.cand_cert_id, candidate.candidate_id)
        uow.pathfinder.delete_candidate_cert(delete_cand_cert)
        uow.commit()
        delete_cand_cert.delete_cand_cert_on_elastic()


def delete_candidate_education(cmd: pathfinder_commands.DeleteCandidateEducation, uow: PathfinderUoW):
    """
    Delete the candidate education record in postgres and elastic on the basis of the unique identifier
    """
    with uow:
        candidate = EntityService.get_cand_id_using_unique_ident(DbTables.CANDIDATE_EDUCATION,
                                                                 DbColumns.CAND_EDUCATION_ID,
                                                                 cmd.cand_education_id, uow)
        delete_cand_education = DeleteCandidateEducation(cmd.cand_education_id, candidate.candidate_id)
        uow.pathfinder.delete_candidate_education(delete_cand_education)
        uow.commit()
        delete_cand_education.delete_cand_education_on_elastic()


def delete_candidate_project(cmd: pathfinder_commands.DeleteCandidateProject, uow: PathfinderUoW):
    """
    Delete the candidate project record in postgres and elastic on the basis of the unique identifier
    """
    with uow:
        candidate = EntityService.get_cand_id_using_unique_ident(DbTables.CANDIDATE_PROJECT,
                                                                 DbColumns.CAND_PROJ_ID,
                                                                 cmd.cand_proj_id, uow)
        delete_cand_proj = DeleteCandidateProject(cmd.cand_proj_id, candidate.candidate_id)
        uow.pathfinder.delete_candidate_project(delete_cand_proj)
        delete_cand_proj.delete_cand_project_on_elastic()
        uow.commit()


def delete_candidate_skill(cmd: pathfinder_commands.DeleteCandidateSkill, uow: PathfinderUoW):
    """
    Delete the candidate skill record in postgres and elastic on the basis of the unique identifier
    """
    with uow:
        candidate = EntityService.get_cand_id_using_unique_ident(DbTables.CANDIDATE_SKILL,
                                                                 DbColumns.CAND_SKILL_ID,
                                                                 cmd.cand_skill_id, uow)
        delete_cand_skill = DeleteCandidateSkill(cmd.cand_skill_id, candidate.candidate_id)
        uow.pathfinder.delete_candidate_skill(delete_cand_skill)
        uow.commit()
        delete_cand_skill.delete_cand_skill_on_elastic()


def delete_candidate_work_exp(cmd: pathfinder_commands.DeleteCandidateWorkExperience, uow: PathfinderUoW):
    """
    Delete the candidate work exp record in postgres and elastic on the basis of the unique identifier
    """
    with uow:
        candidate = EntityService.get_cand_id_using_unique_ident(DbTables.CANDIDATE_WORK_EXP,
                                                                 DbColumns.CAND_WORK_EXP_ID,
                                                                 cmd.cand_work_exp_id, uow)
        delete_cand_work_exp = DeleteCandidateWorkExp(cmd.cand_work_exp_id, candidate.candidate_id)
        uow.pathfinder.delete_candidate_work_exp(delete_cand_work_exp)
        uow.commit()
        delete_cand_work_exp.delete_cand_work_exp_on_elastic()


def update_visa_details(cmd: pathfinder_commands.UpdateVisaDetails, uow: PathfinderUoW):
    with uow:
        visa_details = VisaDetails(
            cmd.candidate_id,
            cmd.visa_type,
            cmd.country,
            cmd.valid_from,
            cmd.valid_till,
            cmd.cand_visa_id
        )
        uow.pathfinder.update_visa_details(cmd.id, visa_details)
        if cmd.cand_visa_id:
            visa_details.update_elastic()
        visa_details.update_candidate_profile_timestamp()
        uow.commit()


def delete_visa_details(cmd: pathfinder_commands.DeleteVisaDetails, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.delete_visa_details(cmd.id)
        uow.commit()


def create_bookmark(cmd: pathfinder_commands.CreateBookmark, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.create_bookmark(
            Bookmark(
                cmd.candidate_id,
                cmd.job_id,
                datetime.now()
            )
        )
        uow.commit()


def update_candidate_onboarding(cmd: pathfinder_commands.UpdateCandidateOnboardingStatus, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.update_candidate_onboarding_status(cmd.candidate_id, cmd.new_user)
        uow.commit()


def express_interest(cmd: pathfinder_commands.ExpressInterest, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.express_interest(
            ExpressInterest(
                cmd.candidate_id,
                cmd.job_id,
                datetime.now(tz).strftime('%Y-%m-%d %H:%M:%S')
            )
        )
        uow.commit()


def add_job_feedback(cmd: pathfinder_commands.CreateJobFeedback, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.add_job_feedback(
            JobFeedback(
                cmd.candidate_id,
                cmd.job_id,
                cmd.preferred,
                cmd.rating,
                cmd.relevant,
                cmd.reason
            )
        )
        uow.commit()


def update_social_profile(cmd: pathfinder_commands.UpdateSocialProfile, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.update_social_profiles(
            SocialProfiles(
                cmd.candidate_id,
                cmd.linkedin,
                cmd.twitter,
                cmd.stackoverflow,
                cmd.github
            )
        )
        uow.pathfinder.update_profile_timestamp(cmd.candidate_id)
        uow.commit()


def upsert_applicable_titles(cmd: pathfinder_commands.UpsertApplicableTitles, uow: PathfinderUoW, queue_conn: QueueUoW):
    with uow:
        applicable_titles = CandidateApplicableTitle(
            cmd.candidate_id,
            cmd.titles
        )
        uow.pathfinder.upsert_applicable_titles(
            applicable_titles
        )
        applicable_titles.update_candidate_profile_timestamp()
        uow.commit()
        payload = cmd.__dict__
        with queue_conn:
            if queue_conn.tenant_id is not None:
                payload['TENANT-ID'] = queue_conn.tenant_id
                queue_conn.queue_repo.publish_applicable_titles_update_task(payload)


def upsert_applicable_domains(
        cmd: pathfinder_commands.UpsertApplicableDomains, uow: PathfinderUoW, queue_conn: QueueUoW
):
    with uow:
        applicable_domains = CandidateApplicableDomain(
            cmd.candidate_id,
            cmd.domains
        )
        uow.pathfinder.upsert_applicable_domains(
            applicable_domains
        )
        applicable_domains.update_candidate_profile_timestamp()
        uow.commit()
        payload = cmd.__dict__
        with queue_conn:
            if queue_conn.tenant_id is not None:
                payload['TENANT-ID'] = queue_conn.tenant_id
                queue_conn.queue_repo.publish_applicable_domain_update_task(payload)


def create_specialization_feedback(cmd: pathfinder_commands.CreateSpecializationFeedback, uow: PathfinderUoW):
    with uow:
        skills_list = [skill.lower() for skill in cmd.skills]
        skills_string = '-'.join(skills_list)
        hash_obj = hashlib.md5(skills_string.encode())
        specialization_hash = hash_obj.hexdigest()
        uow.pathfinder.create_specialization_feedback(
            SpecializationFeedback(
                cmd.candidate_id,
                cmd.specialization_id,
                cmd.liked,
                cmd.rank,
                cmd.feedback,
                specialization_hash
            )
        )
        uow.commit()


def add_candidate_interested_skills(cmd: pathfinder_commands.AddCandidateInterestedSkills, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.add_candidate_interested_skills(
            CandidateInterestedSkills(
                cmd.candidate_id,
                cmd.skill_name,
                False,
                True
            )
        )
        uow.commit()


def add_skill_feedback(cmd: pathfinder_commands.AddSkillFeedback, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.add_skill_feedback(
            SkillFeedback(
                cmd.candidate_id,
                cmd.skill_name,
                cmd.liked,
                cmd.rank,
                cmd.feedback
            )
        )
        uow.commit()


def revoke_specialization_interest(cmd: pathfinder_commands.RevokeSpecializationInterest, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.revoke_specialization_interest(
            cmd.candidate_id,
            cmd.specialization_id
        )
        uow.commit()


def revoke_skill_interest(cmd: pathfinder_commands.RevokeSkillInterest, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.revoke_skill_interest(
            cmd.candidate_id,
            cmd.id
        )
        uow.commit()


def express_interest_role(cmd: pathfinder_commands.ExpressInterestRole, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.express_interest_role(
            ExpressInterestRole(
                cmd.candidate_id,
                cmd.role_id,
                True
            )
        )
        uow.commit()


def bookmark_career_path(cmd: pathfinder_commands.BookmarkCareerPath, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.bookmark_career_path(
            BookmarkCareerPath(
                cmd.candidate_id,
                cmd.role_name,
                cmd.role_id
            )
        )
        uow.commit()


def delete_bookmark_career_path(cmd: pathfinder_commands.DeleteBookmarkCareerPath, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.delete_bookmark_career_path(cmd.id)
        uow.commit()


def delete_bookmark(cmd: pathfinder_commands.DeleteBookmark, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.delete_bookmark(cmd.id)
        uow.commit()


def revoke_interest_in_career_path(cmd: pathfinder_commands.RevokeInterestCareerPath, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.revoke_interest_in_career_path(
            cmd.candidate_id,
            cmd.role_id,
        )
        uow.commit()


def add_interested_course(cmd: pathfinder_commands.CandidateCourses, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.add_interested_course(
            CandidateCourses(
                cmd.candidate_id,
                cmd.course_id,
                False,
                []
            )
        )
        uow.commit()


def mark_course_completed(cmd: pathfinder_commands.MarkCourse, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.mark_course_completed(
            cmd.candidate_id,
            cmd.course_id
        )
        uow.commit()


def upsert_job(cmd: pathfinder_commands.UpsertJob, uow: PathfinderUoW):
    with uow:
        job = PathfinderJob(
            Job(
                cmd.job_id,
                cmd.demand_status,
                cmd.start_date,
                cmd.end_date,
                cmd.title,
                cmd.apply_by,
                cmd.posted_date,
                cmd.job_description,
                cmd.location_id,
                cmd.account_id,
                cmd.project_id,
                cmd.resource_manager_id,
                cmd.hiring_manager_id,
                cmd.open_positions,
                cmd.education_qualification,
                cmd.grade_id,
                cmd.sub_grade_id,
                cmd.experience_upper,
                cmd.experience_lower,
                cmd.domain_id,
                cmd.shift,
                cmd.practice_id,
                cmd.function_id,
                cmd.bu_id,
                cmd.role_id,
                cmd.department_id,
                cmd.external_job_code,
                cmd.hot_job,
                cmd.position_start_date,
                cmd.primary_skills,
                cmd.secondary_skills,
                cmd.additional_skills
            )
        )
        uow.pathfinder.upsert_job(
            job
        )
        job.upsert_elastic()
        uow.commit()


def delete_job(cmd: pathfinder_commands.DeleteJob, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.delete_job(
            cmd.job_id
        )
        uow.commit()

def upsert_job_project(cmd: pathfinder_commands.UpsertJobProject, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.upsert_job_project(cmd.project_id,
            ProjectJob(
                cmd.name,
                cmd.short_name,
                cmd.project_id,
                cmd.status,
                cmd.cost_center,
                cmd.effective_date,
                cmd.start_date,
                cmd.end_date,
                cmd.description,
                cmd.account_id,
                cmd.subsidiary_id,
                cmd.skills
            )
        )
        uow.commit()

def create_job_project(cmd: pathfinder_commands.CreateJobProject, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.create_job_project(
            ProjectJob(
                cmd.name,
                cmd.short_name,
                cmd.project_id,
                cmd.status,
                cmd.cost_center,
                cmd.effective_date,
                cmd.start_date,
                cmd.end_date,
                cmd.description,
                cmd.account_id,
                cmd.subsidiary_id,
                cmd.skills
            )
        )
        uow.commit()


def upsert_job_on_elastic_event(
        event: pathfinder_events.UpsertJobOnElastic, uow: PathfinderSQLUoW, elastic: ElasticUoW
):
    with uow:
        job_dict = event.__dict__
        job_dict['project_details'] = None
        job_dict['location'] = None
        job_dict['grade'] = None
        job_dict['sub_grade'] = None
        job_dict['domain'] = None
        job_dict['practice'] = None
        job_dict['function'] = None
        job_dict['bu'] = None
        job_dict['role'] = None
        job_dict['department'] = None
        job_dict['account'] = None
        job_dict['subsidiary'] = None

        # project_details = EntityService.get_job_project_by_project_id_code(job_dict['project_id'], uow)
        project_details = uow.session.execute(
            """SELECT name, project_id, status, to_char(effective_date, 'YYYY-MM-DD') AS effective_date,
            to_char(start_date, 'YYYY-MM-DD') AS start_date, CAST(account_id AS VARCHAR) AS account_id,
            to_char(end_date, 'YYYY-MM-DD') AS end_date, description, skills, 
            CAST(subsidiary_id AS VARCHAR) AS subsidiary_id FROM project_job WHERE id = :project_id""",
            dict(project_id=job_dict['project_id'])
        ).first()
        if project_details is not None:
            job_dict['project_details'] = {
                'name': project_details.name,
                'project_id': project_details.project_id,
                'status': project_details.status,
                'effective_date': project_details.effective_date,
                'start_date': project_details.start_date,
                'end_date': project_details.end_date,
                'description': project_details.description,
                'account_id': project_details.account_id,
                'subsidiary_id': project_details.subsidiary_id,
                'skills': project_details.skills
            }

        # location = EntityService.get_location_by_id(job_dict['location_id'], uow)
        location = uow.session.execute(
            "SELECT city, country, state FROM location WHERE id = :location_id",
            dict(location_id=job_dict['location_id'])
        ).first()
        if location is not None:
            job_dict['location'] = {
                'city': location.city,
                'country': location.country,
                'state': location.state
            }

        # grade = EntityService.get_grade_by_id(job_dict['grade_id'], uow)
        grade = uow.session.execute(
            "SELECT grade_code, grade_description, level FROM grade WHERE id = :grade_id",
            dict(grade_id=job_dict['grade_id'])
        ).first()
        if grade is not None:
            job_dict['grade'] = {
                'grade_code': grade.grade_code,
                'grade_description': grade.grade_description,
                'grade_level': grade.level
            }

        sub_grade = EntityService.get_sub_grade_by_id(job_dict['sub_grade_id'], uow)
        if sub_grade is not None:
            job_dict['sub_grade'] = {
                'sub_grade_code': sub_grade.sub_grade_code,
                'sub_grade_description': sub_grade.sub_grade_description,
                'sub_grade_level': sub_grade.level
            }

        # domain = EntityService.get_domain_by_id(job_dict['domain_id'], uow)
        domain = uow.session.execute(
            "SELECT domain_id, domain_name FROM domain WHERE id = :domain_id",
            dict(domain_id=job_dict['domain_id'])
        ).first()
        if domain is not None:
            job_dict['domain'] = {
                'domain_id': domain.domain_id,
                'domain_name': domain.domain_name
            }

        # practice = EntityService.get_practice_by_id(job_dict['practice_id'], uow)
        practice = uow.session.execute(
            "SELECT practice_id, practice_name FROM practice WHERE id = :practice_id",
            dict(practice_id=job_dict['practice_id'])
        ).first()
        if practice is not None:
            job_dict['practice'] = {
                'practice_id': practice.practice_id,
                'practice_name': practice.practice_name
            }

        # function = EntityService.get_function_by_id(job_dict['function_id'], uow)
        function = uow.session.execute(
            "SELECT function_name FROM function WHERE id = :function_id",
            dict(function_id=job_dict['function_id'])
        ).first()
        if function is not None:
            job_dict['function'] = function.function_name

        # bu = EntityService.get_business_unit_by_id(job_dict['bu_id'], uow)
        bu = uow.session.execute(
            "SELECT name FROM business_unit WHERE id = :bu_id",
            dict(bu_id=job_dict['bu_id'])
        ).first()
        if bu is not None:
            job_dict['bu'] = bu.name

        # role = EntityService.get_role_by_id(job_dict['role_id'], uow)
        role = uow.session.execute(
            "SELECT role_name, role_id FROM role WHERE id = :role_id",
            dict(role_id=job_dict['role_id'])
        ).first()
        if role is not None:
            job_dict['role'] = {
                'role_id': role.role_id,
                'role_name': role.role_name
            }

        department = uow.session.execute(
            "SELECT name FROM department WHERE id = :department_id",
            dict(department_id=job_dict['department_id'])
        ).first()
        if department is not None:
            job_dict['department'] = department.name

        # account = EntityService.get_account_by_id(job_dict['project_details']['account_id'], uow)
        account = uow.session.execute(
            "SELECT account_id, account_name FROM account WHERE id = :account_id",
            dict(account_id=job_dict['project_details']['account_id'])
        ).first()
        if account is not None:
            job_dict['account'] = {
                'account_id': account.account_id,
                'account_name': account.account_name
            }

        subsidiary = uow.session.execute(
            "SELECT name FROM subsidiary WHERE id = :subsidiary_id",
            dict(subsidiary_id=job_dict['project_details']['subsidiary_id'])
        ).first()
        if subsidiary is not None:
            job_dict['subsidiary'] = subsidiary.name

        with elastic:
            try:
                elastic.elastic_repo.upsert_job(job_dict, job_dict['job_id'])
            except Exception as e:
                rollbar.report_exc_info()
                raise ElasticError('Failed to add Job Id: {}'.format(job_dict['job_id']))

        return True


def update_candidate_profile_timestamp_event(
        event: pathfinder_events.UpdateCandidateProfileTimestamp, uow: PathfinderUoW
):
    with uow:
        uow.pathfinder.update_profile_timestamp(event.candidate_id)
        uow.commit()


def add_skill_course(cmd: pathfinder_commands.AddSkillCourse, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.upsert_course_skills(
            cmd.candidate_id,
            cmd.course_id,
            cmd.skill
        )
        uow.commit()


def delete_skill_course(cmd: pathfinder_commands.DeleteSkillCourse, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.delete_course_skills(
            cmd.candidate_id,
            cmd.course_id,
            cmd.skill
        )
        uow.commit()


def upsert_candidate_role_skills(cmd: pathfinder_commands.UpsertCandidateRoleSkills, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.upsert_candidate_role_skills(
            CandidateRoleSkills(
                cmd.candidate_id,
                cmd.role_id,
                cmd.title,
                cmd.skills
            )
        )
        uow.commit()


def upsert_job_grade(cmd: pathfinder_commands.UpsertGradeIngestion, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.upsert_job_grade(cmd.job_id, cmd.low_grade, cmd.high_grade)
        uow.commit()


def upsert_job_subgrade(cmd: pathfinder_commands.UpsertSubGradeIngestion, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.upsert_job_subgrade(cmd.job_id, cmd.low_subgrade, cmd.high_subgrade)
        uow.commit()


def upsert_job_function(cmd: pathfinder_commands.UpsertJobFunctionIngestion, uow: PathfinderUoW):
    with uow:
        uow.pathfinder.upsert_job_function(cmd.job_id, cmd.function_id)
        uow.commit()


def _get_existing_candidate(candidate_id: str, uow: PathfinderSQLUoW, elastic: ElasticUoW):
    try:
        existing_candidate = elastic.elastic_repo.get_candidate_by_id(candidate_id)
    except ElasticsearchException as e:
        _, candidate = EntityService.get_candidate_data_by_candidate_id(candidate_id, uow)
        try:
            event = pathfinder_events.UpsertCandidateOnElastic(**dict(candidate))
            upsert_candidate_in_elastic_event(event, uow, elastic)
            existing_candidate = elastic.elastic_repo.get_candidate_by_id(candidate_id)
        except ElasticsearchException as e:
            raise TdpException(TdpErrorMessage.CANDIDATE_NOT_FOUND_ELASTIC, TdpErrorCode.CANDIDATE_NOT_FOUND_ELASTIC)
    return existing_candidate


def upsert_candidate_skill_in_elastic(event: pathfinder_events.UpsertCandidateSkillOnElastic, uow: PathfinderSQLUoW,
                                      elastic: ElasticUoW):
    with elastic:
        event_skill: Dict = event.__dict__
        existing_candidate = _get_existing_candidate(event_skill['candidate_id'], uow, elastic)

        skills: List = []
        new_skill = {
            'name': event_skill['name'],
            'skill_type': event_skill['skill_type'],
            'proficiency': event_skill['proficiency'],
            'candidate_id': event_skill['candidate_id'],
            'experience_in_years': event_skill['experience_in_years'],
            'experience_in_months': event_skill['experience_in_months'],
            'last_used_month': event_skill['last_used_month'],
            'last_used_year': event_skill['last_used_year'],
            'cand_skill_id': event_skill['cand_skill_id']
        }
        try:
            if 'skills' in existing_candidate['_source']:
                for skill in existing_candidate['_source']['skills']:
                    if event_skill['name'].lower() != skill['name'].lower():
                        skills.append(skill)

            skills.append(new_skill)
            existing_candidate['_source']['skills'] = skills
            elastic.elastic_repo.upsert_candidate(existing_candidate['_source'], event_skill['candidate_id'])
        except ElasticsearchException as e:
            _skill = EntityService.get_skill_by_candidate_id_and_skill_name(
                event_skill['candidate_id'], event_skill['name'], uow
            )
            cmd = pathfinder_commands.DeleteSkill(
                _skill.id, (_skill.name, _skill.skill_type, event_skill['candidate_id'])
            )
            delete_skill(cmd, uow, None)
            raise TdpException(TdpErrorMessage.SKILL_UPDATE_FAILED_ELASTIC, TdpErrorCode.SKILL_UPDATE_FAILED_ELASTIC)
        except Exception as ex:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.SKILL_UPDATE_FAILED_ELASTIC, TdpErrorCode.SKILL_UPDATE_FAILED_ELASTIC)


def update_candidate_skill_in_elastic(event: pathfinder_events.UpsertCandidateSkillOnElastic, uow: PathfinderSQLUoW,
                                      elastic: ElasticUoW):
    """
    Update the candidate skill record from elastic using the unique identifier
    """
    with elastic:
        event_update_skill: Dict = event.__dict__
        query = {
            "script": {
                "source": "def targets = ctx._source.skills.findAll(skill -> { for (condition in params.conditions.entrySet()) {if (skill[condition.getKey()] != condition.getValue()) {return false;}}return true;});for (skill in targets) {for (change in params.changes.entrySet()) {skill[change.getKey()] = change.getValue()}}",
                "params": {
                    "conditions": {
                        "cand_skill_id": event_update_skill['cand_skill_id']
                    },
                    "changes": {
                        'name': event_update_skill['name'],
                        'skill_type': event_update_skill['skill_type'],
                        'proficiency': event_update_skill['proficiency'],
                        'experience_in_years': event_update_skill['experience_in_years'],
                        'experience_in_months': event_update_skill['experience_in_months'],
                        'last_used_month': event_update_skill['last_used_month'],
                        'last_used_year': event_update_skill['last_used_year']
                    }
                }
            }
        }
        try:
            elastic.elastic_repo.update_candidate_skill(query=query, doc_id=event_update_skill['candidate_id'])
        except ElasticsearchException:
            raise TdpException(TdpErrorMessage.SKILL_UPDATE_FAILED_ELASTIC,
                               TdpErrorCode.SKILL_UPDATE_FAILED_ELASTIC)
        except Exception:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.SKILL_UPDATE_FAILED_ELASTIC,
                               TdpErrorCode.SKILL_UPDATE_FAILED_ELASTIC)


def upsert_candidate_certificate_in_elastic(event: pathfinder_events.UpsertCandidateCertificateElastic,
                                            uow: PathfinderSQLUoW, elastic: ElasticUoW):
    with elastic:
        event_certificate: Dict = event.__dict__

        existing_candidate = _get_existing_candidate(event_certificate['candidate_id'], uow, elastic)

        certificates: List = []
        new_certificate = {
            'title': event_certificate['title'],
            'certificate_id': event_certificate['certificate_id'],
            'skills': event_certificate['skills'],
            'certificate_url': event_certificate['certificate_url'],
            'image_url': event_certificate['image_url'],
            'valid_from': event_certificate['valid_from'],
            'valid_to': event_certificate['valid_to'],
            'issued_by': event_certificate['issued_by'],
            'expires': event_certificate['expires'],
            'file_name': event_certificate['file_name'],
            'cand_cert_id': event_certificate['cand_cert_id']
        }
        try:
            if 'certificate' in existing_candidate['_source']:
                for certificate in existing_candidate['_source']['certificate']:
                    if not (event_certificate['title'].lower() == certificate['title'].lower() and
                        event_certificate['issued_by'].lower() == certificate['issued_by'].lower()):
                        certificates.append(certificate)

            certificates.append(new_certificate)
            existing_candidate['_source']['certificate'] = certificates
            existing_candidate['_source']['update_time'] = datetime.now(tz).strftime('%Y-%m-%dT%H:%M:%S')
            elastic.elastic_repo.upsert_candidate(existing_candidate['_source'], event_certificate['candidate_id'])
        except ElasticsearchException as e:
            raise TdpException(TdpErrorMessage.CERTIFICATE_UPDATE_FAILED_ELASTIC, TdpErrorCode.CERTIFICATE_UPDATE_FAILED_ELASTIC)
        except Exception as ex:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.CERTIFICATE_UPDATE_FAILED_ELASTIC, TdpErrorCode.CERTIFICATE_UPDATE_FAILED_ELASTIC)


def update_candidate_certificate_in_elastic(event: pathfinder_events.UpsertCandidateCertificateElastic,
                                        uow: PathfinderSQLUoW, elastic: ElasticUoW):
    """
    Update the candidate certificate record from elastic using the unique identifier
    """
    with elastic:
        event_update_cert: Dict = event.__dict__
        query = {
            "script": {
                "source": "def targets = ctx._source.certificate.findAll(cert -> { for (condition in params.conditions.entrySet()) {if (cert[condition.getKey()] != condition.getValue()) {return false;}}return true;});for (cert in targets) {for (change in params.changes.entrySet()) {cert[change.getKey()] = change.getValue()}}",
                "params": {
                    "conditions": {
                        "cand_cert_id": event_update_cert['cand_cert_id']
                    },
                    "changes": {
                        'title': event_update_cert['title'],
                        'certificate_id': event_update_cert['certificate_id'],
                        'skills': event_update_cert['skills'],
                        'certificate_url': event_update_cert['certificate_url'],
                        'image_url': event_update_cert['image_url'],
                        'valid_from': event_update_cert['valid_from'],
                        'valid_to': event_update_cert['valid_to'],
                        'issued_by': event_update_cert['issued_by'],
                        'expires': event_update_cert['expires'],
                        'file_name': event_update_cert['file_name'],
                    }
                }
            }
        }
        try:
            elastic.elastic_repo.update_candidate_cert(query=query, doc_id=event_update_cert['candidate_id'])
        except ElasticsearchException:
            raise TdpException(TdpErrorMessage.CERTIFICATE_UPDATE_FAILED_ELASTIC,
                               TdpErrorCode.CERTIFICATE_UPDATE_FAILED_ELASTIC)
        except Exception:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.CERTIFICATE_UPDATE_FAILED_ELASTIC,
                               TdpErrorCode.CERTIFICATE_UPDATE_FAILED_ELASTIC)


def upsert_candidate_project_in_elastic(event: pathfinder_events.UpsertCandidateProjectElastic,
                                        uow: PathfinderSQLUoW, elastic: ElasticUoW):
    with elastic:
        event_project: Dict = event.__dict__
        existing_candidate = _get_existing_candidate(event_project['candidate_id'], uow, elastic)

        projects: List = []
        new_project = {
            'project_name': event_project['project_name'],
            'project_id': event_project['project_id'],
            'assignment_start_date': event_project['assignment_start_date'],
            'assignment_end_date': event_project['assignment_end_date'],
            'responsibilities': event_project['responsibilities'],
            'is_current_employee': event_project['is_current_employee'],
            'skills': event_project['skills'],
            'allocation_percentage': event_project['allocation_percentage'],
            'cand_proj_id': event_project.get('cand_proj_id',None),
            'is_company_project': event_project.get('is_company_project', None)

        }
        try:
            if 'projects' in existing_candidate['_source']:
                for project in existing_candidate['_source']['projects']:
                    if event_project['project_id'] != project['project_id'] or\
                       (event_project['project_id'] == project['project_id']
                       and event_project['assignment_start_date'] != project['assignment_start_date']):
                        projects.append(project)

            projects.append(new_project)
            existing_candidate['_source']['projects'] = projects
            existing_candidate['_source']['update_time'] = datetime.now(tz).strftime('%Y-%m-%dT%H:%M:%S')
            elastic.elastic_repo.upsert_candidate(existing_candidate['_source'], event_project['candidate_id'])
        except ElasticsearchException as e:
            raise TdpException(TdpErrorMessage.PROJECT_UPDATE_FAILED_ELASTIC, TdpErrorCode.PROJECT_UPDATE_FAILED_ELASTIC)
        except Exception as ex:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.PROJECT_UPDATE_FAILED_ELASTIC, TdpErrorCode.PROJECT_UPDATE_FAILED_ELASTIC)


def update_candidate_project_in_elastic(event: pathfinder_events.UpsertCandidateProjectElastic,
                                        uow: PathfinderSQLUoW, elastic: ElasticUoW):
    """
    Update the candidate project record from elastic using the unique identifier
    """
    with elastic:
        event_update_project: Dict = event.__dict__
        query = {
            "script": {
                "source": "def targets = ctx._source.projects.findAll(project -> { for (condition in params.conditions.entrySet()) {if (project[condition.getKey()] != condition.getValue()) {return false;}}return true;});for (project in targets) {for (change in params.changes.entrySet()) {project[change.getKey()] = change.getValue()}}",
                "params": {
                    "conditions": {
                        "cand_proj_id": event_update_project['cand_proj_id']
                    },
                    "changes": {
                        'project_name': event_update_project['project_name'],
                        'project_id': event_update_project['project_id'],
                        'assignment_start_date': event_update_project['assignment_start_date'],
                        'assignment_end_date': event_update_project['assignment_end_date'],
                        'responsibilities': event_update_project['responsibilities'],
                        'is_current_employee': event_update_project['is_current_employee'],
                        'skills': event_update_project['skills'],
                        'allocation_percentage': event_update_project['allocation_percentage'],
                        'is_company_project': event_update_project.get('is_company_project', None)
                    }
                }
            }
        }
        try:
            elastic.elastic_repo.update_candidate_project(query=query, doc_id=event_update_project['candidate_id'])
        except ElasticsearchException:
            raise TdpException(TdpErrorMessage.PROJECT_UPDATE_FAILED_ELASTIC,
                               TdpErrorCode.PROJECT_UPDATE_FAILED_ELASTIC)
        except Exception:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.PROJECT_UPDATE_FAILED_ELASTIC,
                               TdpErrorCode.PROJECT_UPDATE_FAILED_ELASTIC)


def upsert_work_experience_in_elastic(event: pathfinder_events.UpsertWorkExperienceElastic,
                                      uow: PathfinderSQLUoW, elastic: ElasticUoW):
    with elastic:
        event_work_exp: Dict = event.__dict__
        existing_candidate = _get_existing_candidate(event_work_exp['candidate_id'], uow, elastic)

        work_experiences: List = []
        new_experience = {
            'title': event_work_exp['title'],
            'start_date': event_work_exp['start_date'],
            'end_date': event_work_exp['end_date'],
            'company': event_work_exp['company'],
            'employment_type': event_work_exp['employment_type'],
            'location': event_work_exp['location'],
            'responsibilities': event_work_exp['responsibilities'],
            'current_working_status': event_work_exp['current_working_status'],
            'cand_work_exp_id': event_work_exp['cand_work_exp_id']
        }
        try:
            if 'work_experience' in existing_candidate['_source']:
                for experience in existing_candidate['_source']['work_experience']:
                    if not (event_work_exp['title'] == experience['title']  and
                            event_work_exp['company'] == experience['company'] ):
                        work_experiences.append(experience)

            work_experiences.append(new_experience)
            existing_candidate['_source']['work_experience'] = work_experiences
            existing_candidate['_source']['update_time'] = datetime.now(tz).strftime('%Y-%m-%dT%H:%M:%S')
            elastic.elastic_repo.upsert_candidate(existing_candidate['_source'], event_work_exp['candidate_id'])

        except ElasticsearchException as e:
            raise TdpException(TdpErrorMessage.WORK_EXP_UPDATE_FAILED_ELASTIC, TdpErrorCode.WORK_EXP_UPDATE_FAILED_ELASTIC)
        except Exception as ex:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.WORK_EXP_UPDATE_FAILED_ELASTIC, TdpErrorCode.WORK_EXP_UPDATE_FAILED_ELASTIC)


def update_work_experience_in_elastic(event: pathfinder_events.UpsertWorkExperienceElastic,
                                      uow: PathfinderSQLUoW, elastic: ElasticUoW):
    """
    Update the candidate work exp record from elastic using the unique identifier
    """
    with elastic:
        event_update_work_exp: Dict = event.__dict__
        query = {
            "script": {
                "source": "def targets = ctx._source.work_experience.findAll(work_exp -> { for (condition in params.conditions.entrySet()) {if (work_exp[condition.getKey()] != condition.getValue()) {return false;}}return true;});for (work_exp in targets) {for (change in params.changes.entrySet()) {work_exp[change.getKey()] = change.getValue()}}",
                "params": {
                    "conditions": {
                        "cand_work_exp_id": event_update_work_exp['cand_work_exp_id']
                    },
                    "changes": {
                        'title': event_update_work_exp['title'],
                        'start_date': event_update_work_exp['start_date'],
                        'end_date': event_update_work_exp['end_date'],
                        'company': event_update_work_exp['company'],
                        'employment_type': event_update_work_exp['employment_type'],
                        'location': event_update_work_exp['location'],
                        'responsibilities': event_update_work_exp['responsibilities'],
                        'current_working_status': event_update_work_exp['current_working_status']
                    }
                }
            }
        }
        try:
            elastic.elastic_repo.update_candidate_work_exp(query=query, doc_id=event_update_work_exp['candidate_id'])
        except ElasticsearchException:
            raise TdpException(TdpErrorMessage.WORK_EXP_UPDATE_FAILED_ELASTIC,
                               TdpErrorCode.WORK_EXP_UPDATE_FAILED_ELASTIC)
        except Exception:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.WORK_EXP_UPDATE_FAILED_ELASTIC,
                               TdpErrorCode.WORK_EXP_UPDATE_FAILED_ELASTIC)


def upsert_education_in_elastic(event: pathfinder_events.UpsertCandidateEducationElastic,
                                uow: PathfinderSQLUoW, elastic: ElasticUoW):
    with elastic:
        event_education: Dict = event.__dict__
        existing_candidate = _get_existing_candidate(event_education['candidate_id'], uow, elastic)

        educations: List = []
        new_education = {
            'institute': event_education['institute'],
            'course': event_education['course'],
            'start_date': event_education['start_date'],
            'end_date': event_education['end_date'],
            'location_id': event_education['location_id'],
            'score': event_education['score'],
            'studying': event_education['studying'],
            'cand_education_id': event_education['cand_education_id']
        }
        try:
            if 'education' in existing_candidate['_source']:
                for education in existing_candidate['_source']['education']:
                    if not (event_education['institute'] == education['institute'] and
                            event_education['course'] == education['course']):
                        educations.append(education)

            educations.append(new_education)
            existing_candidate['_source']['education'] = educations
            existing_candidate['_source']['update_time'] = datetime.now(tz).strftime('%Y-%m-%dT%H:%M:%S')
            elastic.elastic_repo.upsert_candidate(existing_candidate['_source'], event_education['candidate_id'])

        except ElasticsearchException as e:
            raise TdpException(TdpErrorMessage.EDUCATION_UPDATE_FAILED_ELASTIC, TdpErrorCode.EDUCATION_UPDATE_FAILED_ELASTIC)
        except Exception as ex:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.EDUCATION_UPDATE_FAILED_ELASTIC, TdpErrorCode.EDUCATION_UPDATE_FAILED_ELASTIC)


def update_education_in_elastic(event: pathfinder_events.UpsertCandidateEducationElastic,
                                uow: PathfinderSQLUoW, elastic: ElasticUoW):
    """
    Update the candidate education record from elastic using the unique identifier
    """
    with elastic:
        event_update_education: Dict = event.__dict__
        query = {
            "script": {
                "source": "def targets = ctx._source.education.findAll(education -> { for (condition in params.conditions.entrySet()) {if (education[condition.getKey()] != condition.getValue()) {return false;}}return true;});for (education in targets) {for (change in params.changes.entrySet()) {education[change.getKey()] = change.getValue()}}",
                "params": {
                    "conditions": {
                        "cand_education_id": event_update_education['cand_education_id']
                    },
                    "changes": {
                        'institute': event_update_education['institute'],
                        'course': event_update_education['course'],
                        'start_date': event_update_education['start_date'],
                        'end_date': event_update_education['end_date'],
                        'location_id': event_update_education['location_id'],
                        'score': event_update_education['score'],
                        'studying': event_update_education['studying']
                    }
                }
            }
        }
        try:
            elastic.elastic_repo.update_candidate_education(query=query, doc_id=event_update_education['candidate_id'])
        except ElasticsearchException:
            raise TdpException(TdpErrorMessage.EDUCATION_UPDATE_FAILED_ELASTIC,
                               TdpErrorCode.EDUCATION_UPDATE_FAILED_ELASTIC)
        except Exception:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.EDUCATION_UPDATE_FAILED_ELASTIC,
                               TdpErrorCode.EDUCATION_UPDATE_FAILED_ELASTIC)


def upsert_candidate_visa_in_elastic(event: pathfinder_events.UpsertCandidateVisaElastic,
                                     uow: PathfinderSQLUoW, elastic: ElasticUoW):
    with elastic:
        event_visa: Dict = event.__dict__
        existing_candidate = _get_existing_candidate(event_visa['candidate_id'], uow, elastic)

        visa_details: List = []
        new_visa = {
            'visa_type': event_visa['visa_type'],
            'country': event_visa['country'],
            'valid_from': event_visa['valid_from'],
            'valid_till': event_visa['valid_till'],
            'cand_visa_id': event_visa['cand_visa_id']
        }
        try:
            if 'visa_details' in existing_candidate['_source']:
                for visa in existing_candidate['_source']['visa_details']:
                    if not (event_visa['visa_type'] == visa['visa_type']  and
                            event_visa['country'] == visa['country']):
                        visa_details.append(visa)

            visa_details.append(new_visa)
            existing_candidate['_source']['visa_details'] = visa_details
            existing_candidate['_source']['update_time'] = datetime.now(tz).strftime('%Y-%m-%dT%H:%M:%S')
            elastic.elastic_repo.upsert_candidate(existing_candidate['_source'], event_visa['candidate_id'])

        except ElasticsearchException as e:
            raise TdpException(TdpErrorMessage.VISA_UPDATE_FAILED_ELASTIC, TdpErrorCode.VISA_UPDATE_FAILED_ELASTIC)
        except Exception as ex:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.VISA_UPDATE_FAILED_ELASTIC, TdpErrorCode.VISA_UPDATE_FAILED_ELASTIC)


def update_candidate_visa_in_elastic(event: pathfinder_events.UpsertCandidateVisaElastic,
                                     uow: PathfinderSQLUoW, elastic: ElasticUoW):
    """
    Update the candidate visa record from elastic using the unique identifier
    """
    with elastic:
        event_update_visa: Dict = event.__dict__
        query = {
            "script": {
                "source": "def targets = ctx._source.visa_details.findAll(visa -> { for (condition in params.conditions.entrySet()) {if (visa[condition.getKey()] != condition.getValue()) {return false;}}return true;});for (visa in targets) {for (change in params.changes.entrySet()) {visa[change.getKey()] = change.getValue()}}",
                "params": {
                    "conditions": {
                        "cand_visa_id": event_update_visa['cand_visa_id']
                    },
                    "changes": {
                        'visa_type': event_update_visa['visa_type'],
                        'country': event_update_visa['country'],
                        'valid_from': event_update_visa['valid_from'],
                        'valid_till': event_update_visa['valid_till']
                    }
                }
            }
        }
        try:
            elastic.elastic_repo.update_candidate_visa(query=query, doc_id=event_update_visa['candidate_id'])
        except ElasticsearchException:
            raise TdpException(TdpErrorMessage.VISA_UPDATE_FAILED_ELASTIC,
                               TdpErrorCode.VISA_UPDATE_FAILED_ELASTIC)
        except Exception:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.VISA_UPDATE_FAILED_ELASTIC,
                               TdpErrorCode.VISA_UPDATE_FAILED_ELASTIC)


def delete_candidate_visa_in_elastic(event: pathfinder_events.DeleteCandidateVisaFromElastic,
                                     uow: PathfinderSQLUoW, elastic: ElasticUoW):
    """
    Delete the candidate visa record from elastic using the unique identifier
    """
    with elastic:
        event_delete_visa: Dict = event.__dict__
        query = {
            "script": {
                "source": "ctx._source.visa_details.removeIf(visa -> visa.cand_visa_id == params.visa_id)",
                "params": {
                    "visa_id": event_delete_visa['cand_visa_id']
                }
            }
        }
        try:
            elastic.elastic_repo.delete_candidate_visa(query=query, doc_id=event_delete_visa['cand_id'])
        except ElasticsearchException:
            raise TdpException(TdpErrorMessage.VISA_DELETE_FAILED_ELASTIC, TdpErrorCode.VISA_DELETE_FAILED_ELASTIC)
        except Exception:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.VISA_DELETE_FAILED_ELASTIC, TdpErrorCode.VISA_DELETE_FAILED_ELASTIC)


def delete_candidate_cert_in_elastic(event: pathfinder_events.DeleteCandidateCertFromElastic,
                                     uow: PathfinderSQLUoW, elastic: ElasticUoW):
    """
    Delete the candidate cert record from elastic using the unique identifier
    """
    with elastic:
        event_delete_cert: Dict = event.__dict__
        query = {
            "script": {
                "source": "ctx._source.certificate.removeIf(cert -> cert.cand_cert_id == params.cert_id)",
                "params": {
                    "cert_id": event_delete_cert['cand_cert_id']
                }
            }
        }
        try:
            elastic.elastic_repo.delete_candidate_cert(query=query, doc_id=event_delete_cert['cand_id'])
        except ElasticsearchException:
            raise TdpException(TdpErrorMessage.CERT_DELETE_FAILED_ELASTIC, TdpErrorCode.CERT_DELETE_FAILED_ELASTIC)
        except Exception:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.CERT_DELETE_FAILED_ELASTIC, TdpErrorCode.CERT_DELETE_FAILED_ELASTIC)


def delete_candidate_education_in_elastic(event: pathfinder_events.DeleteCandidateEducationFromElastic,
                                     uow: PathfinderSQLUoW, elastic: ElasticUoW):
    """
    Delete the candidate education record from elastic using the unique identifier
    """
    with elastic:
        event_delete_education: Dict = event.__dict__
        query = {
            "script": {
                "source": "ctx._source.education.removeIf"
                          "(education -> education.cand_education_id == params.education_id)",
                "params": {
                    "education_id": event_delete_education['cand_education_id']
                }
            }
        }
        try:
            elastic.elastic_repo.delete_candidate_education(query=query, doc_id=event_delete_education['cand_id'])
        except ElasticsearchException:
            raise TdpException(TdpErrorMessage.EDUCATION_DELETE_FAILED_ELASTIC,
                               TdpErrorCode.EDUCATION_DELETE_FAILED_ELASTIC)
        except Exception:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.EDUCATION_DELETE_FAILED_ELASTIC,
                               TdpErrorCode.EDUCATION_DELETE_FAILED_ELASTIC)


def delete_candidate_project_in_elastic(event: pathfinder_events.DeleteCandidateProjectFromElastic,
                                     uow: PathfinderSQLUoW, elastic: ElasticUoW):
    """
    Delete the candidate project record from elastic using the unique identifier
    """
    with elastic:
        event_delete_project: Dict = event.__dict__
        project_delete_query = {
            "script": {
                "source": "ctx._source.projects.removeIf"
                          "(project -> project.cand_proj_id == params.proj_id)",
                "params": {
                    "proj_id": event_delete_project['cand_proj_id']
                }
            }
        }
        allocation_delete_query = {
            "script": {
                "source": "ctx._source.project_candidate.removeIf"
                          "(project -> project.cand_proj_id == params.proj_id)",
                "params": {
                    "proj_id": event_delete_project['cand_proj_id']
                }
            }
        }
        try:
            elastic.elastic_repo.delete_candidate_project(query=project_delete_query, doc_id=event_delete_project['cand_id'])
        except ElasticsearchException:
            raise TdpException(TdpErrorMessage.PROJECT_DELETE_FAILED_ELASTIC,
                               TdpErrorCode.PROJECT_DELETE_FAILED_ELASTIC)
        try:
            elastic.elastic_repo.delete_candidate_project(query=allocation_delete_query, doc_id=event_delete_project['cand_id'])
        except ElasticsearchException:
            raise TdpException(TdpErrorMessage.PROJECT_DELETE_FAILED_ELASTIC,
                               TdpErrorCode.PROJECT_DELETE_FAILED_ELASTIC)
        except Exception:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.PROJECT_DELETE_FAILED_ELASTIC,
                               TdpErrorCode.PROJECT_DELETE_FAILED_ELASTIC)


def delete_candidate_skill_in_elastic(event: pathfinder_events.DeleteCandidateSkillFromElastic,
                                     uow: PathfinderSQLUoW, elastic: ElasticUoW):
    """
    Delete the candidate skill record from elastic using the unique identifier
    """
    with elastic:
        event_delete_skill: Dict = event.__dict__
        query = {
            "script": {
                "source": "ctx._source.skills.removeIf"
                          "(skill -> skill.cand_skill_id == params.skill_id)",
                "params": {
                    "skill_id": event_delete_skill['cand_skill_id']
                }
            }
        }
        try:
            elastic.elastic_repo.delete_candidate_skill(query=query, doc_id=event_delete_skill['cand_id'])
        except ElasticsearchException:
            raise TdpException(TdpErrorMessage.SKILL_DELETE_FAILED_ELASTIC,
                               TdpErrorCode.SKILL_DELETE_FAILED_ELASTIC)
        except Exception:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.SKILL_DELETE_FAILED_ELASTIC,
                               TdpErrorCode.SKILL_DELETE_FAILED_ELASTIC)


def delete_candidate_work_exp_in_elastic(event: pathfinder_events.DeleteCandidateWorkExpFromElastic,
                                     uow: PathfinderSQLUoW, elastic: ElasticUoW):
    """
    Delete the candidate work exp record from elastic using the unique identifier
    """
    with elastic:
        event_delete_work_exp: Dict = event.__dict__
        query = {
            "script": {
                "source": "ctx._source.work_experience.removeIf"
                          "(workexp -> workexp.cand_work_exp_id == params.work_exp_id)",
                "params": {
                    "work_exp_id": event_delete_work_exp['cand_work_exp_id']
                }
            }
        }
        try:
            elastic.elastic_repo.delete_candidate_work_exp(query=query, doc_id=event_delete_work_exp['cand_id'])
        except ElasticsearchException:
            raise TdpException(TdpErrorMessage.WORK_EXP_DELETE_FAILED_ELASTIC,
                               TdpErrorCode.WORK_EXP_DELETE_FAILED_ELASTIC)
        except Exception:
            rollbar.report_exc_info()
            raise TdpException(TdpErrorMessage.WORK_EXP_DELETE_FAILED_ELASTIC,
                               TdpErrorCode.WORK_EXP_DELETE_FAILED_ELASTIC)


EVENT_HANDLERS = {
    pathfinder_events.UpsertJobOnElastic: [upsert_job_on_elastic_event],
    pathfinder_events.UpdateCandidateProfileTimestamp: [update_candidate_profile_timestamp_event],
    pathfinder_events.UpsertCandidateOnElastic: [upsert_candidate_in_elastic_event],
    pathfinder_events.UpsertCandidateSkillOnElastic: [upsert_candidate_skill_in_elastic],
    pathfinder_events.UpdateCandidateSkillOnElastic: [update_candidate_skill_in_elastic],
    pathfinder_events.UpsertCandidateCertificateElastic: [upsert_candidate_certificate_in_elastic],
    pathfinder_events.UpdateCandidateCertificateElastic: [update_candidate_certificate_in_elastic],
    pathfinder_events.UpsertCandidateProjectElastic: [upsert_candidate_project_in_elastic],
    pathfinder_events.UpdateCandidateProjectElastic: [update_candidate_project_in_elastic],
    pathfinder_events.UpsertWorkExperienceElastic: [upsert_work_experience_in_elastic],
    pathfinder_events.UpdateWorkExperienceElastic: [update_work_experience_in_elastic],
    pathfinder_events.UpsertCandidateEducationElastic: [upsert_education_in_elastic],
    pathfinder_events.UpdateCandidateEducationElastic: [update_education_in_elastic],
    pathfinder_events.UpsertCandidateVisaElastic: [upsert_candidate_visa_in_elastic],
    pathfinder_events.UpdateCandidateVisaElastic: [update_candidate_visa_in_elastic],
    pathfinder_events.DeleteCandidateVisaFromElastic: [delete_candidate_visa_in_elastic],
    pathfinder_events.DeleteCandidateCertFromElastic: [delete_candidate_cert_in_elastic],
    pathfinder_events.DeleteCandidateEducationFromElastic: [delete_candidate_education_in_elastic],
    pathfinder_events.DeleteCandidateProjectFromElastic: [delete_candidate_project_in_elastic],
    pathfinder_events.DeleteCandidateSkillFromElastic: [delete_candidate_skill_in_elastic],
    pathfinder_events.DeleteCandidateWorkExpFromElastic: [delete_candidate_work_exp_in_elastic]
}

COMMAND_HANDLERS = {
    pathfinder_commands.CreateCandidate: add_candidate,
    pathfinder_commands.UpdateCandidate: update_candidate,
    pathfinder_commands.UpdateIngestionCandidate: update_ingestion_candidate,
    pathfinder_commands.UpsertSkill: upsert_skill,
    pathfinder_commands.UpdateSkill: update_skill,
    pathfinder_commands.DeleteSkill: delete_skill,
    pathfinder_commands.UpsertApplicationsIngestion: upsert_application_ingestion,
    pathfinder_commands.CreateApplications: add_applications,
    pathfinder_commands.UpsertCandidateProject: upsert_candidate_project,
    pathfinder_commands.UpdateCandidateProject: update_candidate_project,
    pathfinder_commands.UpsertCandidateCertificate: upsert_candidate_certificate,
    pathfinder_commands.UpdateCandidateCertificate: update_candidate_certificate,
    pathfinder_commands.DeleteCandidateCertificate: delete_candidate_certificate,
    pathfinder_commands.UpsertEducation: upsert_education,
    pathfinder_commands.UpdateEducation: update_education,
    pathfinder_commands.UpsertWorkExperience: upsert_work_experience,
    pathfinder_commands.UpdateWorkExperience: update_work_experience,
    pathfinder_commands.UpsertPreferences: upsert_preferences,
    pathfinder_commands.CreateSpecialization: create_specialization,
    pathfinder_commands.UpdateSpecialization: update_specialization,
    pathfinder_commands.UpsertVisaDetails: upsert_visa_details,
    pathfinder_commands.UpdateVisaDetails: update_visa_details,
    pathfinder_commands.CreateBookmark: create_bookmark,
    pathfinder_commands.ExpressInterest: express_interest,
    pathfinder_commands.CreateJobFeedback: add_job_feedback,
    pathfinder_commands.UpdateSocialProfile: update_social_profile,
    pathfinder_commands.UpsertApplicableTitles: upsert_applicable_titles,
    pathfinder_commands.UpsertApplicableDomains: upsert_applicable_domains,
    pathfinder_commands.CreateSpecializationFeedback: create_specialization_feedback,
    pathfinder_commands.AddCandidateInterestedSkills: add_candidate_interested_skills,
    pathfinder_commands.AddSkillFeedback: add_skill_feedback,
    pathfinder_commands.RevokeSpecializationInterest: revoke_specialization_interest,
    pathfinder_commands.RevokeSkillInterest: revoke_skill_interest,
    pathfinder_commands.ExpressInterestRole: express_interest_role,
    pathfinder_commands.BookmarkCareerPath: bookmark_career_path,
    pathfinder_commands.DeleteBookmarkCareerPath: delete_bookmark_career_path,
    pathfinder_commands.DeleteEducation: delete_education,
    pathfinder_commands.DeleteWorkExperience: delete_work_experience,
    pathfinder_commands.DeleteVisaDetails: delete_visa_details,
    pathfinder_commands.DeleteBookmark: delete_bookmark,
    pathfinder_commands.RevokeInterestCareerPath: revoke_interest_in_career_path,
    pathfinder_commands.CandidateCourses: add_interested_course,
    pathfinder_commands.MarkCourse: mark_course_completed,
    pathfinder_commands.UpsertJob: upsert_job,
    pathfinder_commands.DeleteJob: delete_job,
    pathfinder_commands.WithdrawApplication: withdraw_applications,
    pathfinder_commands.UpsertJobProject: upsert_job_project,
    pathfinder_commands.CreateJobProject: create_job_project,
    pathfinder_commands.UpdateCandidateOnboardingStatus: update_candidate_onboarding,
    pathfinder_commands.AddSkillCourse: add_skill_course,
    pathfinder_commands.DeleteSkillCourse: delete_skill_course,
    pathfinder_commands.UpsertCandidateRoleSkills: upsert_candidate_role_skills,
    pathfinder_commands.UpsertGradeIngestion: upsert_job_grade,
    pathfinder_commands.UpsertSubGradeIngestion: upsert_job_subgrade,
    pathfinder_commands.UpsertJobFunctionIngestion: upsert_job_function,
    pathfinder_commands.DeleteCandidateVisa: delete_candidate_visa,
    pathfinder_commands.DeleteCandidateCert: delete_candidate_cert,
    pathfinder_commands.DeleteCandidateEducation: delete_candidate_education,
    pathfinder_commands.DeleteCandidateProject: delete_candidate_project,
    pathfinder_commands.DeleteCandidateSkill: delete_candidate_skill,
    pathfinder_commands.DeleteCandidateWorkExperience: delete_candidate_work_exp
}
