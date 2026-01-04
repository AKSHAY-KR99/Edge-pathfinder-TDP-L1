# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form
import time
from typing import List

from flask import request
from flask_restful import Resource, reqparse
from marshmallow import ValidationError, EXCLUDE
from sqlalchemy.exc import IntegrityError, DatabaseError
from bootstrap import pathfinder_bootstrap
from bootstrap.app_response import get_response, response_list
from domain.commands import pathfinder_commands
from service_layer.exceptions.tdp_error import TdpErrorCode, TdpErrorMessage
from service_layer.input_validations import pathfinder_validations
from service_layer.services.dashboard.dashboard_service import DashboardService
from service_layer.controllers.tenant_access_controller import TenantAccessController
from tenancy.tenancy_checker import fetch_tenant
from service_layer.exceptions.tdp_exceptions import ElasticError, TdpException, CustomException
from service_layer.services import pathfinder_service
from service_layer.controllers.auth_controller import login_required
from infrastructure.adapters.sql.constants import DbTables, DbColumns
from utils.collection_utils import extract_rm_id, get_manager_id_from_access_token
import rollbar

message_bus = pathfinder_bootstrap.bootstrap()
dashboard_service = DashboardService()


class CandidateIngestionResource(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.CandidateIngestionSchema()
            payload = schema.load(request.get_json())
            processed_payload, candidate_exists, error = pathfinder_service.prepare_candidate_ingestion_data(payload, kwargs['uow'])
            if error:
                return {'response': False, 'message': error}, 202
            rollbar_logging_payload = {
                "header_info": {
                    "tenant_id": dict(request.headers).get('Tenant-Id', '')
                },
                "candidate_id": payload.get('candidate_id', ''),
                "tenant_id": payload.get('tenant_id', ''),
                "client_id": payload.get('client_id', ''),
                "email": payload.get('email', '')
            }
            rollbar.report_message(
                f"candidate_ingestion_api_header_info-{rollbar_logging_payload.get('candidate_id', '')}", "info",
                extra_data={"logging_info": rollbar_logging_payload})
            # upsert candidate into DS elastic
            pathfinder_service.upsert_candidate_in_ds_elastic(payload, kwargs['tenant_id'], kwargs['queue_conn'],
                                                              kwargs['uow'], kwargs['elastic'])
            if not candidate_exists:
                cmd = pathfinder_commands.CreateCandidate(
                    **processed_payload
                )
                message_bus.handle(cmd)
                return get_response(None, "Candidate Created", 2010), 201
            else:
                cmd = pathfinder_commands.UpdateIngestionCandidate(
                    **processed_payload
                )
                message_bus.handle(cmd)
                return get_response(None, "Candidate Updated", 2010), 201
        except ValidationError as err:
            return get_response(None, err.messages, 4000, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', 4000, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), \
                   500


class CandidateWrite(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def post(self, *args, **kwargs):
        schema = pathfinder_validations.CandidateWritePostSchema()
        payload = schema.load(request.get_json())
        processed_payload, error_msg = pathfinder_service.prepare_candidate_data(payload, kwargs['uow'])
        if processed_payload is not False:
            cmd = pathfinder_commands.CreateCandidate(
                **processed_payload
            )
            message_bus.handle(cmd)
            return {'response': 'success'}, 201
        else:
            return {'response': 'failure', 'message': error_msg}, 202



        except ValidationError as err:
            return get_response(None, err.messages, 4000, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', 4000, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def put(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.CandidateWritePutSchema()
            payload = schema.load(request.get_json())
            pic_url = pathfinder_service.get_picture_obj(payload['candidate_id'], kwargs['uow'])
            payload['picture_url'] = pic_url['result'][0]
            cmd = pathfinder_commands.UpdateCandidate(
                **payload
            )
            message_bus.handle(cmd)
            return {'response': 'success'}, 201
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        except Exception as err:
            return {'response': 'failure', 'message': err.messages}, 500

class CandidateRead(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.get_candidate_by_id(kwargs['candidate_id'], kwargs['minio'], kwargs['uow'], kwargs['tenant_id'])
        if not result:
            return {'response': 'failure', 'msg': 'Candidate not found'}, 202
        return {'response': 'success', 'results': result}, 200


class CandidateIngestionRead(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        result = pathfinder_service.get_candidate_by_id(kwargs['candidate_id'], kwargs['minio'], kwargs['uow'], kwargs['tenant_id'])
        return get_response(result), 200


class CandidateResume(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    #@login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.CandidateResumeSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        result = pathfinder_service.pathfinder_parsing(
            payload,
            kwargs['tenant_id'],
            kwargs['minio'],
            kwargs['ds_service'],
            kwargs['uow'],
            kwargs['queue_conn'],
            kwargs['elastic']
        )
        if result['response'] is False:
            return result, 202
        return result, 201

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def put(self, *args, **kwargs):
        cmd = pathfinder_commands.UpdateCandidateOnboardingStatus(
            **request.get_json(),
        )
        message_bus.handle(cmd)
        return {'response': True}, 201

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def delete(self, *args, **kwargs):
        try:
            candidate_id = kwargs['candidate_id']
            result = pathfinder_service.get_resume_url(candidate_id, kwargs['uow'], kwargs['minio'])
            return get_response(result, code=201), 201
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 500, False), 500


class CandidateMetadata(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def get(self, candidate_id, *args, **kwargs):
        print(kwargs)
        result = pathfinder_service.fetch_candidate_metadata(candidate_id, kwargs['uow'], kwargs['tenant_id'], job_id=request.args.get('job_id'))
        print(result, flush=True)
        if result['response'] is False:
            return result, 202
        return result, 200

class JobCustomMetadata(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def get(self, job_id, *args, **kwargs):
        job_id = job_id.strip().replace('$','/')
        result = pathfinder_service.fetch_job_custom_metadata(job_id, kwargs['uow'], kwargs['tenant_id'])
        print(result, flush=True)
        if result['response'] is False:
            return result, 202
        return result, 200

class JobMetadata(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def get(self, job_id, *args, **kwargs):
        result = pathfinder_service.fetch_job_metadata(job_id, kwargs['uow'])
        if result['response'] is False:
            return result, 202
        return result, 200

class TenantAccessControl(Resource):
    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        return True, 200

class CandidatePicture(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        result = pathfinder_service.picture_storage(
            request.get_json(),
            kwargs['minio'],
            kwargs['uow']
        )
        if result['response'] is False:
            return result, 202
        return result, 201


class JobSearch(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.JobSearchSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        results = pathfinder_service.job_search(
            payload,
            kwargs['elastic'],
            kwargs['ds_service'],
            kwargs['uow'],
            kwargs['rules_service'],
            kwargs['tenant_id']
        )
        if results['response'] is False:
            return results, 202
        return results, 200


class ResultFilters(Resource):
    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):

        try:
            payload = request.get_json()
            payload["tenant_id"] = kwargs['tenant_id']
            print(f"[2449] - payload data {payload}")
            tenant_access_control = TenantAccessController(payload["tenant_id"])
            group_sbu_check = tenant_access_control.get_group_sbu_param()
            exclude_expired_job = tenant_access_control.get_exclude_expired_jobs_param()
            results = pathfinder_service.get_filters_by_query(payload, kwargs['uow'],group_sbu_check, exclude_expired_job)
            print(f"[2449] - suggestion results data {results}")
            if not results:
                return {'response': False, 'msg': 'Result not found'}, 202
            return {'response': True, 'results': results}, 200
        except ValidationError as err:
            return get_response(None, err.messages, 400, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', 400, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 500, False), 500


class JobSearchApplyFilter(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.JobSearchApplyFilter()
            payload = schema.load(request.get_json())
            results = pathfinder_service.get_recommended_jobs(
                payload,
                kwargs['elastic'],
                kwargs['ds_service'],
                kwargs['uow'],
                kwargs['rules_service'],
                kwargs['tenant_id']
            )
            return get_response(results ), 200
        except ValidationError as err:
            rollbar.report_exc_info()
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            rollbar.report_exc_info()
            return get_response(None, err.messages, err.code, False), 202
        except DatabaseError as ex:
            rollbar.report_exc_info()
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            print(err)
            return get_response('failure', 'Something went wrong', 5000, False), 500


class JobWrite(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.JobWriteSchema()
            payload = request.get_json()

            #--- Call JD Analysis API ---
            pskills = payload.get("primary_skills")
            sskills = payload.get("secondary_skills")
            jd_text = payload.get("job_description")
            title = payload.get("title")
            additional_skills = pathfinder_service.get_additional_skills(pskills, sskills, jd_text, title, kwargs['tenant_id'])
            payload["additional_skills"] = additional_skills
            payload = schema.load(payload)
            processed_payload, error_msg = pathfinder_service.prepare_job_data(payload, kwargs['uow'], kwargs['tenant_id'])
            rollbar_logging_payload = {
                "header_info": {
                    "tenant_id": dict(request.headers).get('Tenant-Id', '')
                },
                "job_id": payload.get('job_id', ''),
                "tenant_id": payload.get('tenant_id', ''),
                "client_id": payload.get('client_id', '')
            }
            rollbar.report_message(f"job_ingestion_api_header_info-{rollbar_logging_payload.get('job_id', '')}", "info", extra_data={"logging_info": rollbar_logging_payload})
            if processed_payload is not False:
                cmd = pathfinder_commands.UpsertJob(
                    **processed_payload
                )
                message_bus.handle(cmd)
                return {'response': True}, 201
            else:
                return {'response': False, 'message': error_msg}, 202
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        except ElasticError as e:
            return {'response': False, 'message': str(e)}, 202
        except Exception as ex:
            return {'response': False, 'message': str(ex)}, 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def delete(self, job_id, *args, **kwargs):
        cmd = pathfinder_commands.DeleteJob(
            job_id
        )
        message_bus.handle(cmd)
        return {'response': True}, 201


class CertificatePicture(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.CertificatePictureSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        result = pathfinder_service.certificate_storage(
            payload,
            kwargs['minio'],
            kwargs['uow']
        )
        if result['response'] is False:
            return result, 202
        return result, 201


class SocialProfileUpdate(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def put(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.SocialProfileUpdateSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        cmd = pathfinder_commands.UpdateSocialProfile(
            **payload
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class SkillWrite(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.SkillWriteSchema()
            for each_skill in request.get_json():
                schema.load(each_skill, partial=('id',))
            payload = request.get_json()
            if len(payload) == 0:
                raise TdpException(TdpErrorMessage.NO_SKILL, TdpErrorCode.NO_SKILL)

            candidate_skills: List = pathfinder_service.get_skills_by_id_type(kwargs['uow'], payload[0]['candidate_id'])
            if len(candidate_skills) >= 45:
                raise TdpException(TdpErrorMessage.SKILL_LIMIT_EXCEED, TdpErrorCode.SKILL_LIMIT_EXCEED)

            check_skills: List = pathfinder_service.fetch_specific_skill(payload, kwargs['uow'])
            _existing_skills = [_skill['name'] for _skill in check_skills]
            # if len(check_skills) > 0:
            #     raise TdpException(TdpErrorMessage.SKILL_EXISTS, TdpErrorCode.SKILL_EXISTS)

            for skill in payload:
                pathfinder_service.prepare_skill_write_payload(skill)
                if skill['name'] in _existing_skills:
                    continue
                cmd = pathfinder_commands.UpsertSkill(**skill)
                message_bus.handle(cmd)
            results = pathfinder_service.fetch_specific_skill(payload, kwargs['uow'])
            return get_response(results, code=2010), 201
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def put(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.SkillWriteSchema()
            for each_skill in request.get_json():
                schema.load(each_skill)
            payload = request.get_json()
            for skill in payload:
                pathfinder_service.prepare_skill_write_payload(skill)
                cmd = pathfinder_commands.UpdateSkill(**skill)
                message_bus.handle(cmd)
            results = pathfinder_service.fetch_specific_skill(payload, kwargs['uow'])
            return get_response(results), 201
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def delete(self, *args, **kwargs):
        try:
            skill_detail_result = pathfinder_service.fetch_skill_detail_by_skill_id(kwargs['skill_id'], message_bus.uow)
            if skill_detail_result['response']:
                cmd = pathfinder_commands.DeleteSkill(
                    kwargs['skill_id'], skill_detail_result['skill_detail']
                )
                message_bus.handle(cmd)
            return get_response({"id": kwargs['skill_id']}, message="skill deleted"), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500


class SkillRead(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        try:
            results = pathfinder_service.get_skills_by_candidate_id(kwargs['candidate_id'], kwargs['uow'])
            return get_response(results), 200
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500


class ApplicationsWrite(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.ApplicationsWriteSchema()
            payload = schema.load(request.get_json())
            request_data = payload
            tenant_access_control = TenantAccessController(kwargs['tenant_id'])
            is_project_manager_check_required = tenant_access_control.get_project_manager_required_param()

            if is_project_manager_check_required:
                project_mngr_count = pathfinder_service.get_project_manager_count(payload['candidate_id'],
                                                                                  payload['job_id'],
                                                                                  kwargs['uow'])
                if project_mngr_count > 1:
                    return {'response': 'success'}, 201

            result = pathfinder_service.check_job_application(request_data, 'applied', kwargs['uow'])
            if result:

                notification_response = pathfinder_service.send_job_notification(
                    payload['candidate_id'], payload['job_id'], 'applied',
                    kwargs['rules_service'], kwargs['tenant_id']
                )
                if notification_response['status']:
                    cmd = pathfinder_commands.CreateApplications(
                        **request_data
                    )
                    message_bus.handle(cmd)

                    return {'response': 'success'}, 201

                else:
                    return {'response': 'success', 'message': notification_response['message']}, 202
            else:
                return {'response': False, 'message': 'Candidate has already applied for the Job'}, 202
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        except Exception as ex:
            return {'response': 'failure', 'message': 'Something went wrong'}, 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def put(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.ApplicationsWriteSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        request_data = payload
        result = pathfinder_service.check_job_application(request_data, 'withdraw', kwargs['uow'])
        if result:
            custom_status, approval_check = pathfinder_service.update_candidate_application_custom(payload, kwargs['uow'],
                                            kwargs['rules_service'],kwargs['tenant_id']
                                            )
            if approval_check and custom_status:
                    return {'response': 'success'}, 201
            if not custom_status:
                return {'response': False, 'message': 'Rules serivce failure'}, 202
            applied_on = pathfinder_service.check_applied_date_for_withdrawn_jobs(payload, kwargs['uow'])
            request_data['applied_on'] = applied_on if applied_on else None

            notification_response = pathfinder_service.send_job_notification(
                payload['candidate_id'], payload['job_id'], 'withdraw',
                kwargs['rules_service'], kwargs['tenant_id'], applied_on
            )
            if notification_response['status']:
                cmd = pathfinder_commands.WithdrawApplication(
                    **request_data
                )
                message_bus.handle(cmd)
                return {'response': 'success'}, 201
            else:
                return {'response': 'success', 'message': notification_response['message']}, 202
            # else:
            #     return {'response': False, 'message': 'Your application is proposed by RM hence cannot Withdraw'}
        else:
            return {'response': False, 'message': 'Could not find application for the given Job'}, 202


class AppliedJobsRead(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        if kwargs.get('candidate_id') and kwargs.get('job_id'):
            job_id = kwargs['job_id'].replace('$', '/')
            result = pathfinder_service.line_manager_approved_rejected_details(kwargs['candidate_id'], job_id,
                                                                               kwargs['uow'], kwargs['tenant_id'],
                                                                               kwargs['elastic'], email_status_check=True)
            result = result[job_id]
        else:
            applied_jobs = pathfinder_service.get_applied_jobs_by_candidate_id(kwargs['candidate_id'], kwargs['uow'])
            result = pathfinder_service.check_application_withdraw_check(applied_jobs, kwargs['candidate_id'],
                                                                     kwargs['tenant_id'], kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'Candidate not found'}, 202
        return {'response': 'success', 'results': result}, 200


class AppliedJobsReadNew(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        withdrawn_job_ids = pathfinder_service.get_withdrawn_job_id_by_candidate_id(kwargs['candidate_id'], \
                                                                                    kwargs['uow'])
        result = pathfinder_service.get_applied_jobs_by_candidate_id_2(kwargs['candidate_id'], \
            kwargs['uow'], withdrawn_job_ids, kwargs['elastic'])
        if not result:
            return {'response': 'failure', 'msg': 'Candidate not found'}, 202
        return {'response': 'success', 'results': result}, 200


class LineManagerApproval(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.LineManagerApprovalApplication()
            payload = schema.load(request.get_json())
            tenant_access_control = TenantAccessController(kwargs['tenant_id'])
            is_project_manager_check_required = tenant_access_control.get_project_manager_required_param()
            pm_check = False
            proj_manager_count = payload.get("proj_manager_count", 0)
            if is_project_manager_check_required:
                application_status = pathfinder_service.get_job_status(payload['candidate_id'],
                                                                       payload['job_id'], kwargs['uow'])
                if application_status is not None:
                    return {'response': 'success', 'message': 'Your application has been rejected. You would not be '
                                                              'allowed to apply again.'}, 202
                pm_check = True
            #LM Check
            headers = request.headers
            lm_check = payload['lm_check']
            rm_check = payload['rm_check']

            if not is_project_manager_check_required:
                if lm_check and not rm_check:
                    lm_candidate_id = kwargs['kv_store'].get('pathfinder'+headers['User-Access-Token'])
                    # The below change is made because during the sso login the token won't be stored in key value store
                    if not lm_candidate_id:
                        lm_candidate_id = get_manager_id_from_access_token(headers['User-Access-Token'])

                    candidate_info = pathfinder_service.fetch_candidate_metadata(payload['candidate_id'], kwargs['uow'], headers['Tenant-Id'])
                    #convert byte string into string using decode
                    if not lm_candidate_id.decode('utf-8')==candidate_info['results']['line_manager_id']:
                        return {'response': 'failure', 'message': 'LM check failed'}, 400

                # if email notification is to be sent to both LM and RM
                if lm_check and rm_check:
                    manager_id = kwargs['kv_store'].get('pathfinder'+headers['User-Access-Token'])
                    # The below change is made because during the sso login the token won't be stored in key value store
                    if not manager_id:
                        manager_id = get_manager_id_from_access_token(headers['User-Access-Token'])
                    is_rm = False
                    candidate_info = pathfinder_service.fetch_candidate_metadata(payload['candidate_id'], kwargs['uow'],
                                                                                 headers['Tenant-Id'])
                    job_rm_info = pathfinder_service.fetch_job_custom_metadata(payload['job_id'], kwargs['uow'], kwargs['tenant_id'])
                    rm_ids = extract_rm_id(job_rm_info['results'])
                    if rm_ids:
                        is_rm = manager_id.decode('utf-8') in rm_ids
                    is_lm = manager_id.decode('utf-8') == candidate_info['results']['line_manager_id']
                    if not is_lm and not is_rm:
                        return {'response': 'failure', 'message': 'LM/RM check failed'}, 400
            else:
                if lm_check and pm_check:
                    pm_candidate_id = kwargs['kv_store'].get('pathfinder' + headers['User-Access-Token'])
                    if not pm_candidate_id:
                        pm_candidate_id = get_manager_id_from_access_token(headers['User-Access-Token'])

                    candidate_info = pathfinder_service.fetch_candidate_metadata(payload['candidate_id'], kwargs['uow'], headers['Tenant-Id'], payload['job_id'])
                    pm_ids = [i['id'] for i in candidate_info.get('results',{}).get('project_manager_details',[])]
                    if not pm_candidate_id.decode('utf-8') in pm_ids:
                        return {'response': 'failure', 'message': 'LM/PM check failed'}, 400

                if not proj_manager_count and not payload.get("application_status", "approved") == "rejected":
                    status = pathfinder_service.set_project_manager_approval_count(payload['candidate_id'],
                                                                    payload['job_id'], 0,
                                                                    kwargs['uow'], True)

                    if not status:
                        return {'response': 'success', 'message': 'Approval pending from other project managers'}, 202

            rejected_status = pathfinder_service.line_manager_approved_rejected_details(payload['candidate_id'], payload['job_id'], kwargs['uow'], kwargs['tenant_id'], kwargs['elastic'], email_status_check=False)
            if rejected_status.get(payload['job_id'], {}).get('can_apply', False) is True:
                payload['rejected_date'] = rejected_status[payload['job_id']]['rejected_date']

            if rejected_status.get(payload['job_id'], {}).get('can_apply', True) is False:
                return {'response': 'success', 'message': 'Your rejected job application not completed 3 months duration'}, 202
            app_status_response = pathfinder_service.send_application_status(payload['candidate_id'],
                                                                             payload['job_id'],
                                                                             payload['release_date'],
                                                                             payload['rejected_date'],
                                                                             payload['application_status'],
                                                                             payload['rejected'],
                                                                             payload['rejection_reason'],
                                                                             payload['additional_comment'],
                                                                             kwargs['rules_service'],
                                                                             kwargs['tenant_id'])
            if is_project_manager_check_required:
                if proj_manager_count and not payload.get("application_status", "approved") == "rejected":
                    status = pathfinder_service.set_project_manager_approval_count(payload['candidate_id'],
                                                                                   payload['job_id'],
                                                                                   proj_manager_count,
                                                                                   kwargs['uow'])
            if app_status_response['status']:
                return {'response': 'success'}, 201
            else:
                return {'response': 'success', 'message': app_status_response['message']}, 202

        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400


class ProjectCandidateWrite(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.ProjectCandidateWriteSchema()
            payload = schema.load(request.get_json(), partial=('id',))
            if payload['account_id'] is not None and payload['account_id'].strip() == "":
                payload['account_id'] = None
            if payload['role_id'] is not None and payload['role_id'].strip() == "":
                payload['role_id'] = None
            pathfinder_service.prepare_project_write_payload(payload, kwargs['uow'])
            cmd = pathfinder_commands.UpsertCandidateProject(
                **payload
            )
            message_bus.handle(cmd)
            return {'response': 'success'}, 201
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        except Exception as err:
            return {'response': 'failure', 'message': 'Something went wrong'}, 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def put(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.ProjectCandidateWriteSchema()
            payload = schema.load(request.get_json())
            pathfinder_service.prepare_project_write_payload(payload, kwargs['uow'])
            cmd = pathfinder_commands.UpdateCandidateProject(
                **payload
            )
            message_bus.handle(cmd)
            results = pathfinder_service.fetch_specific_candidate_project(payload['id'], kwargs['uow'])
            return {'response': 'success', 'results': results}, 201
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400


class ProjectJobWrite(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.ProjectJobWriteSchema()
            payload = schema.load(request.get_json())
            processed_payload = pathfinder_service.prepare_project_job_data_for_write(payload, kwargs['uow'])
            cmd = pathfinder_commands.UpsertJobProject(
                **processed_payload
            )
            message_bus.handle(cmd)
            return {'response': 'success'}, 201
        except ValidationError as err:
            return get_response(None, err.messages, 4000, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', 4000, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), \
                   500


class ProjectCandidateRead(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.get_projects_by_candidate_id(kwargs['candidate_id'], kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'Candidate not found'}, 202
        return {'response': 'success', 'results': result}, 200


class CertificationWrite(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.CertificationWriteSchema()
            payload = schema.load(request.get_json(), partial=('id',))
            pathfinder_service.prepare_certificate_write_payload(payload)
            if 'extension_type' not in payload:
                payload['extension_type'] = None
            # @ [PF-2296]
            # checking if already exist
            results = pathfinder_service.fetch_specific_certification(payload, kwargs['minio'], kwargs['uow'])
            if not results:  # insert
                cmd = pathfinder_commands.UpsertCandidateCertificate(**payload)
                message_bus.handle(cmd)
                results = pathfinder_service.fetch_specific_certification(payload, kwargs['minio'], kwargs['uow'])
                return get_response(results, message="Certificate Added successfully", code=2010), 201
            else:  # update
                return self.put(**{"id": results.get('id')})
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def put(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.CertificationWriteSchema()
            json_data = request.get_json()
            if kwargs.get('id'):
                json_data.update(id=kwargs['id'])
            payload = schema.load(json_data)
            if 'extension_type' not in payload:
                payload['extension_type'] = None
            pathfinder_service.prepare_certificate_write_payload(payload)
            cmd = pathfinder_commands.UpdateCandidateCertificate(**payload)
            message_bus.handle(cmd)
            results = pathfinder_service.fetch_specific_certification(payload, kwargs['minio'], kwargs['uow'])
            return get_response(results, message="Certificate Updated successfully", code=2000), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def delete(self, *args, **kwargs):
        try:
            if kwargs['certificate_id'].strip() in ('', 'undefined', None):
                raise TdpException(TdpErrorMessage.INVALID_CERTIFICATE_ID, TdpErrorCode.INVALID_CERTIFICATE_ID)
            certificate_detail = pathfinder_service.fetch_certificate_detail_by_id(kwargs['certificate_id'],
                                                                                   message_bus.uow)
            if certificate_detail is None:
                raise TdpException(TdpErrorMessage.CERTIFICATE_NOT_FOUND, TdpErrorCode.CERTIFICATE_NOT_FOUND)

            cmd = pathfinder_commands.DeleteCandidateCertificate(
                kwargs['certificate_id'], certificate_detail
            )
            message_bus.handle(cmd)
            return get_response(None, message="Certificate deleted"), 200
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500


class CertificationRead(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        try:
            results = pathfinder_service.get_certificates_by_candidate_id(
                kwargs['candidate_id'], kwargs['minio'], kwargs['uow']
            )
            return get_response(results), 200
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500


class EducationRead(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.get_education_by_candidate_id(kwargs['candidate_id'], kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'Education Details not found'}, 202
        return {'response': 'success', 'results': result}, 200


class EducationWrite(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.EducationWriteSchema()
            payload = schema.load(request.get_json(), partial=('id',))
            # @ [PF-2410]
            # checking if already exist
            results = pathfinder_service.fetch_specific_education(payload, kwargs['uow'])
            pathfinder_service.prepare_education_write_payload(payload)
            if not results:  # insert
                cmd = pathfinder_commands.UpsertEducation(
                    **payload
                )
                message_bus.handle(cmd)
                results = pathfinder_service.fetch_specific_education(payload, kwargs['uow'])
                return {'response': 'success', 'results': results}, 201
            else:  # update
                return self.put(**{"id": results.get('id')})
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        except Exception as err:
            return {'response': 'failure', 'message': 'Something went wrong'}, 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def put(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.EducationWriteSchema()
            json_data = request.get_json()
            if kwargs.get('id'):
                json_data.update(id=kwargs['id'])
            payload = schema.load(json_data)
            pathfinder_service.prepare_education_write_payload(payload)
            cmd = pathfinder_commands.UpdateEducation(
                **payload
            )
            message_bus.handle(cmd)
            results = pathfinder_service.fetch_specific_education(payload, kwargs['uow'])
            return {'response': 'success', 'results': results}, 200
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        except Exception as err:
            return {'response': 'failure', 'message': 'Something went wrong'}, 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def delete(self, *args, **kwargs):
        cmd = pathfinder_commands.DeleteEducation(
            kwargs['education_id']
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class WorkExperienceWrite(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.WorkExperienceWriteSchema()
            payload = schema.load(request.get_json(), partial=('id',))
            pathfinder_service.prepare_work_exp_write_payload(payload)
            results = pathfinder_service.fetch_specific_work_experience(payload, kwargs['uow'],
                                                                        message="Work Experience Added Successfully")
            if not results['results']:
                cmd = pathfinder_commands.UpsertWorkExperience(
                    **payload
                )
                message_bus.handle(cmd)
                results = pathfinder_service.fetch_specific_work_experience(payload, kwargs['uow'],
                                                                            message="Work Experience Added Successfully")
                results['results']["update"] = False
                return get_response(**results), 200
            else:
                return self.put(**{"id": results["results"]['id']})

        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def put(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.WorkExperienceWriteSchema()
            json_payload = request.get_json()
            if kwargs.get("id"):
                json_payload["id"] = kwargs["id"]
            payload = schema.load(json_payload)
            pathfinder_service.prepare_work_exp_write_payload(payload)
            cmd = pathfinder_commands.UpdateWorkExperience(
                **payload
            )
            message_bus.handle(cmd)
            results = pathfinder_service.fetch_specific_work_experience(payload, kwargs['uow'],
                                                                        message="Updated Work Experience Successfully")
            results['results']["update"] = True
            return get_response(**results), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def delete(self, *args, **kwargs):
        work_ex_detail = pathfinder_service.fetch_work_ex_detail_by_id(kwargs['work_experience_id'], message_bus.uow)
        cmd = pathfinder_commands.DeleteWorkExperience(
            kwargs['work_experience_id'], work_ex_detail
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class WorkExperienceRead(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.get_work_experience_by_candidate_id(kwargs['candidate_id'], kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'Work Experience not found'}, 202
        return {'response': 'success', 'results': result}, 200


class PreferencesWrite(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.PreferencesWriteSchema()
            payload = request.get_json()
            preference_payload = schema.load(payload)
            preference_payload.pop("event_payload", None)  # droping event payload
            cmd = pathfinder_commands.UpsertPreferences(
                    **preference_payload
                )
            message_bus.handle(cmd)
            return {'response': 'success'}, 201
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        except Exception as err:
            return {'response': 'failure', 'message': 'Something went wrong'}, 500


class PreferencesRead(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.get_candidate_preferences_by_id(kwargs['candidate_id'], kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'Preferences not found'}, 202
        return {'response': 'success', 'results': result}, 200


class ProfileCompletion(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        tenant_access_control = TenantAccessController(kwargs['tenant_id'])
        resume_mandatory_check = tenant_access_control.get_resume_mandate_param()
        sec_skill_mandatory_check = tenant_access_control.get_sec_skill_mandate_param()
        profile_strength_limit = tenant_access_control.get_profile_completion_param()
        result = pathfinder_service.get_profile_completion_by_candidate_id(kwargs['candidate_id'], kwargs['uow'],
                                                                           resume_mandatory_check,
                                                                           sec_skill_mandatory_check,
                                                                           profile_strength_limit)
        if not result:
            return {'response': 'failure', 'msg': 'Profile not found'}, 202
        return {'response': 'success', 'results': result}, 200


class SpecializationWrite(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    # @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.SpecializationWriteSchema()
            payload = schema.load(request.get_json(), partial=('id',))
            if payload.get('id', False) is not False and payload['id'] is not None:
                check_specialization = pathfinder_service.check_specialization(
                    payload['id'],
                    payload['candidate_id'],
                    kwargs['uow']
                )
            else:
                check_specialization = pathfinder_service.check_specialization(
                    payload['specialization_name'],
                    payload['candidate_id'],
                    kwargs['uow']
                )
            if check_specialization:
                cmd = pathfinder_commands.CreateSpecialization(
                    **payload
                )
                message_bus.handle(cmd)
                if payload.get('id', False) is not False and payload['id'] is not None:
                    result = pathfinder_service.fetch_selected_specialization_by_id(
                        payload['id'],
                        payload['candidate_id'],
                        kwargs['ds_service'],
                        kwargs['uow']
                    )
                else:
                    result = pathfinder_service.fetch_selected_specialization_by_name(
                        payload['specialization_name'],
                        payload['candidate_id'],
                        kwargs['ds_service'],
                        kwargs['uow']
                    )
                if result['response']:
                    return {'response': 'success', 'results': result['result']}, 201
                else:
                    return {'response': 'failure', 'message': result['message']}, 202
            else:
                return {'response': 'failure', 'message': 'Specialization already exists with the same name'}, 202
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        except Exception as err:
            return {'response': 'failure', 'message': 'Something went wrong'}, 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def put(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.SpecializationWriteSchema()
            payload = schema.load(request.get_json())
            cmd = pathfinder_commands.UpdateSpecialization(
                **payload
            )
            message_bus.handle(cmd)
            return {'response': 'success'}, 201
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        except Exception as err:
            return {'response': 'failure', 'message': 'Something went wrong'}, 500


class SpecializationRead(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.get_specialization_by_id(
            kwargs['candidate_id'], kwargs['ds_service'], kwargs['uow']
        )
        if not result:
            return {'response': 'failure', 'msg': 'Specializations not found'}, 202
        return {'response': 'success', 'results': result}, 200


class VisaDetailsWrite(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.VisaDetailsWriteSchema()
            payload = schema.load(request.get_json(), partial=("id",))
            pathfinder_service.prepare_visa_write_payload(payload)
            # @ [PF-2101]
            # checking if already exist
            results = pathfinder_service.fetch_specific_visa(payload, kwargs['uow'])
            if not results:  # insert
                cmd = pathfinder_commands.UpsertVisaDetails(
                    **payload
                )
                message_bus.handle(cmd)
                results = pathfinder_service.fetch_specific_visa(payload, kwargs['uow'])
                return {'response': 'success', 'results': results}, 201
            else:  # update
                return self.put(**{"id": results.get('id')})
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def put(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.VisaDetailsWriteSchema()
            json_data = request.get_json()
            if kwargs.get('id'):
                json_data.update(id=kwargs['id'])
            payload = schema.load(json_data)
            pathfinder_service.prepare_visa_write_payload(payload)
            cmd = pathfinder_commands.UpdateVisaDetails(
                **payload
            )
            message_bus.handle(cmd)
            results = pathfinder_service.fetch_specific_visa(payload, kwargs['uow'])
            return {'response': 'success', 'results': results}, 200
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def delete(self, *args, **kwargs):
        cmd = pathfinder_commands.DeleteVisaDetails(
            kwargs['visa_id']
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class VisaDetailsRead(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.get_visa_details_by_candidate_id(kwargs['candidate_id'], kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'Visa details not found'}, 202
        return {'response': 'success', 'results': result}, 200


class JobRecommendations(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        if int(kwargs['pg_no']) <= 0:
            return {'response': 'failure', 'msg': 'Invalid pg_no'}, 400
        result = pathfinder_service.get_job_recommendations(
            kwargs['candidate_id'], kwargs['pg_no'], kwargs['ds_service'],
            kwargs['uow'], kwargs['rules_service']
        )
        if not result:
            return {'response': 'failure', 'msg': 'No Job Recommendation found'}, 202
        return {'response': 'success', 'results': result}, 200


class BookmarksWrite(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.BookmarksWriteSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        _candidate_id = payload['candidate_id']
        _job_id = payload['job_id']
        check_bookmark = pathfinder_service.check_bookmark(_candidate_id, _job_id, kwargs['uow'])
        if check_bookmark:
            cmd = pathfinder_commands.CreateBookmark(
                **payload
            )
            message_bus.handle(cmd)
            result, bookmark_id = pathfinder_service.get_bookmark(_candidate_id, _job_id, kwargs['uow'])
            if result:
                return {'response': 'success', 'bookmark_id': bookmark_id, 'job_id': _job_id}, 201
            return {'response': False, 'message': 'Failed to bookmark a job'}, 202
        else:
            return {'response': False, 'message': 'Bookmark Already Exists'}, 202

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def delete(self, *args, **kwargs):
        if kwargs.get('job_id', False) is False:
            return {'response': 'failure'}, 405

        cmd = pathfinder_commands.DeleteBookmark(
            kwargs['job_id']
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class BookmarkRead(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.get_bookmarks(kwargs['candidate_id'], kwargs['uow'],
                                                  kwargs['rules_service'], kwargs['tenant_id'])
        if not result:
            return {'response': 'failure', 'msg': 'No Bookmarks found'}, 202
        return {'response': 'success', 'results': result}, 200


class FetchFilters(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.get_smart_job_filters(kwargs['candidate_id'], kwargs['app_id'], kwargs['uow'], kwargs['tenant_id'])
        if not result:
            return {'response': 'failure', 'msg': 'Unable to fetch filters'}, 202
        return {'response': 'success', 'results': result}, 200


class ExpressInterest(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.ExpressInterestSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        if pathfinder_service.check_job_interest(payload['candidate_id'], payload['job_id'], kwargs['uow']):
            cmd = pathfinder_commands.ExpressInterest(
                **payload
            )

            message_bus.handle(cmd)
            payload["tenant_id"] = kwargs['tenant_id']
            tenant_access_control = TenantAccessController(payload["tenant_id"])
            hm_info_check = tenant_access_control.get_hm_info_param()
            res = pathfinder_service.fetch_hm_details(payload['candidate_id'], payload['job_id'], kwargs['uow'],hm_info_check)
            if res:
                return {'response': 'success', "result" : res}, 201
            return {'response': 'success'},201
        else:
            return {'response': 'failure',
                    'message': 'Interest for this job has already been captured'}, 202


class JobDescriptionRead(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        decoded_job_id = kwargs['job_id'].replace('$', '/')
        result = pathfinder_service.get_job_description_by_job_id(decoded_job_id, kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'Job Description not found'}, 202
        return {'response': 'success', 'description': result}, 200


class JobSummaryRead(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        try:
            decoded_job_id = kwargs['job_id'].replace('$', '/')
            tenant_id = kwargs['tenant_id']
            result = pathfinder_service.get_job_summary_by_job_id(decoded_job_id, kwargs['uow'], tenant_id)
            if not result:
                return {'response': 'failure', 'msg': 'Job Summary not found'}, 202
            return result, 200

        except ValidationError as err:
            return {'response': 'failure', 'msg': err.messages}, 202
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return {'response': 'failure', 'msg': message}, 202
        except Exception as err:
            return {'response': 'failure', 'msg': 'Something went wrong'}, 500


class JobCertificate(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        decoded_job_id = kwargs['job_id'].replace('$', '/')
        result = pathfinder_service.get_job_certificates(decoded_job_id, kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'Job Certificates not found'}, 202
        return {'response': 'success', 'results': result}, 200


class FetchTeam(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        decoded_job_id = kwargs['job_id'].replace('$', '/')
        result = pathfinder_service.get_team_by_job_id(decoded_job_id, kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'Unable to fetch team details'}, 202
        return {'response': 'success', 'results': result}


class ProjectDetailsRead(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        decoded_job_id = kwargs['job_id'].replace('$', '/')
        result = pathfinder_service.get_project_details_by_job_id(decoded_job_id, kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'project details not found'}, 202
        return result, 200


class JobFeedbackWrite(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.JobFeedbackWriteSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        feedback_exists = pathfinder_service.job_feedback_exists(
            payload,
            kwargs['uow']
        )
        if feedback_exists:
            return {'response': 'failure', 'message': 'feedback exists'}, 400
        else:
            cmd = pathfinder_commands.CreateJobFeedback(
                **request.get_json()
            )
            message_bus.handle(cmd)
            return {'response': 'success'}, 201


class ApplyFilters(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.ApplyFiltersSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        result = pathfinder_service.get_recommendation_based_on_filter(
            payload, kwargs['ds_service'], kwargs['uow'], kwargs['rules_service'], kwargs['tenant_id']
        )
        if not result:
            return {'response': 'failure', 'msg': 'No Job Recommendation found'}, 202
        return result, 200


class SkillGapAnalysis(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        decoded_job_id = kwargs['job_id'].replace('$', '/')
        result = pathfinder_service.get_skill_gap_analysis(
            kwargs['candidate_id'], decoded_job_id, kwargs['ds_service'], kwargs['uow'], kwargs["tenant_id"]
        )
        if not result['response']:
            return result, 202
        return result, 200


class ApplicableTitlesWrite(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.ApplicableTitlesWriteSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        cmd = pathfinder_commands.UpsertApplicableTitles(
            **payload
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class ApplicableTitlesRead(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.get_applicable_titles_by_id(kwargs['candidate_id'], kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'Applicable Titles not found'}, 202
        return {'response': 'success', 'results': result}, 200


class ApplicableDomainsWrite(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.ApplicableDomainsWriteSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        cmd = pathfinder_commands.UpsertApplicableDomains(
            **payload
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class ApplicableDomainsRead(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.get_applicable_domains_by_id(kwargs['candidate_id'], kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'Applicable Domains not found'}, 202
        return {'response': 'success', 'results': result}, 200


class SpecializationRecommendations(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.fetch_specialization_recommendations(
            kwargs['candidate_id'], kwargs['tenant_id'], kwargs['ds_service'], kwargs['uow']
        )
        if result['response'] is False:
            return {'response': 'failure', 'message': result['message']}, 202
        return result, 200


class ProfileSpecializations(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.fetch_profile_specializations(
            kwargs['candidate_id'], kwargs['tenant_id'], kwargs['ds_service'], kwargs['uow']
        )
        if result['response'] is False:
            return {'response': 'failure', 'message': result['message']}, 202
        return result, 200


class SkillRecommendations(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.fetch_skill_recommendations(
            kwargs['candidate_id'], kwargs['tenant_id'], kwargs['ds_service'], kwargs['uow']
        )
        if result['response'] is False:
            return {'response': 'failure', 'message': result['message']}, 202
        return result, 200


class SkillTrends(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.fetch_skills_trends_for_skill(kwargs['skill'], kwargs['ds_service'])
        if result['response'] is False:
            return {'response': 'failure', 'message': result['message']}, 202
        return result, 200


class CareerPath(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.fetch_career_path_for_current_role(
            kwargs['candidate_id'], kwargs['ds_service'], kwargs['uow'], kwargs['tenant_id']
        )
        if result['response'] is False:
            return {'response': 'failure', 'message': result['message']}, 202
        return result, 200


class CareerPathPredictions(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.fetch_career_path_predictions(
            kwargs['candidate_id'], kwargs['current_role'], kwargs['aspired_role'],
            kwargs['ds_service'], kwargs['uow'], kwargs['tenant_id']
        )
        if result['response'] is False:
            return {'response': 'failure', 'message': result['message']}, 202
        return result, 200


class RoleSkillRecommendations(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        if kwargs['role_name'] != 'undefined':
            result = pathfinder_service.fetch_role_to_skill_mappings(
                kwargs['role_name'], kwargs['candidate_id'], kwargs['ds_service'],
                kwargs['uow'], kwargs['tenant_id']
            )
            if result['response'] is False:
                return {'response': 'failure', 'message': result['message']}, 202
            return result, 200
        else:
            return {'response': 'failure', 'message': 'Bad Input'}, 400


class InterestedSpecializations(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.fetch_interested_specializations(
            kwargs['candidate_id'], kwargs['ds_service'], kwargs['uow']
        )
        if result['response'] is False:
            return {'response': 'failure', 'message': result['message']}, 202
        return result, 200


class SpecializationFeedback(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.SpecializationFeedbackSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        feedback_exists = pathfinder_service.specialization_feedback_exists(
            payload, kwargs['uow']
        )

        if feedback_exists:
            return {
                       'response': 'failure',
                       'message': 'Specialization feedback exists'
                   }, 400
        else:
            cmd = pathfinder_commands.CreateSpecializationFeedback(
                **payload
            )
            message_bus.handle(cmd)
            return {'response': 'success'}, 201


class CandidateInterestedSkills(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.CandidateInterestedSkillsSchema()
            payload = schema.load(request.get_json(), unknown=EXCLUDE)
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        cmd = pathfinder_commands.AddCandidateInterestedSkills(
            **payload
        )
        message_bus.handle(cmd)
        result = pathfinder_service.get_interested_skills_by_skill_name(
            payload['skill_name'],
            payload['candidate_id'],
            kwargs['ds_service'],
            kwargs['uow']
        )
        if result['response']:
            return {'response': 'success', 'result': result['result']}, 201
        return {'response': 'failure', 'result': result['message']}, 202


class FetchCandidateInterestedSkills(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.fetch_interested_skills(kwargs['candidate_id'], kwargs['ds_service'], kwargs['uow'])
        if result['response'] is False:
            return {'response': 'failure', 'message': result['message']}, 202
        return result, 200


class FetchCandidateCurrentStatus(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        try:
            candidate_current_status = pathfinder_service.fetch_current_candidate_status(
                kwargs['candidate_id'], kwargs['ds_service'], kwargs['uow'], kwargs['tenant_id']
            )
            return get_response(candidate_current_status), 200
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500


class SkillFeedback(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.SkillFeedbackSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        feedback_exists = pathfinder_service.skill_feedback_exists(
            payload,
            kwargs['uow']
        )
        if feedback_exists:
            return {'response': 'failure', 'message': 'Skill feedback exists'}, 400
        else:
            cmd = pathfinder_commands.AddSkillFeedback(
                **request.get_json()
            )
            message_bus.handle(cmd)
            return {'response': 'success'}, 201


class RevokeSpecializationInterest(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.RevokeSpecializationInterestSchema()
            payload = schema.load(request.get_json(), unknown=EXCLUDE)
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        if payload.get('specialization_id', False) is not False and payload['specialization_id'] is not None:
            check_specialization = pathfinder_service.check_specialization(
                payload['specialization_id'],
                payload['candidate_id'],
                kwargs['uow']
            )
        else:
            check_specialization = pathfinder_service.check_specialization(
                payload['specialization_name'],
                payload['candidate_id'],
                kwargs['uow']
            )
        if check_specialization:
            if payload.get('specialization_id', False) is not False and payload['specialization_id'] is not None:
                result = pathfinder_service.fetch_selected_specialization_by_id(
                    payload['specialization_id'],
                    payload['candidate_id'],
                    kwargs['ds_service'],
                    kwargs['uow']
                )
            else:
                result = pathfinder_service.fetch_selected_specialization_by_name(
                    payload['specialization_name'],
                    payload['candidate_id'],
                    kwargs['ds_service'],
                    kwargs['uow']
                )
        specialization_details = result["result"]

        cmd = pathfinder_commands.RevokeSpecializationInterest(
            **payload
        )
        message_bus.handle(cmd)
        return {'response': 'success', 'specialization_details': specialization_details}, 201


class RevokeSkillInterest(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.RevokeInterestInSkillSchema()
            payload = schema.load(request.get_json(), unknown=EXCLUDE)
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        skill_name = pathfinder_service.fetch_skill_name(payload, kwargs['uow'])
        cmd = pathfinder_commands.RevokeSkillInterest(
            **payload
        )
        message_bus.handle(cmd)
        return {'response': 'success', 'skill_name': skill_name}, 201


class JobsBasedOnRole(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        if kwargs['role_id'] != 'undefined':
            result = pathfinder_service.fetch_all_jobs_based_on_role(kwargs['role_id'],\
                    kwargs['uow'], kwargs['candidate_id'], kwargs['tenant_id'], kwargs['rules_service'])
            if result['response'] is False:
                return {'response': 'failure', 'message': result['message']}, 202

            pathfinder_service.update_bookmark_on_jobs(
                kwargs['candidate_id'], result['results'], kwargs['uow']
            )

            return result, 200
        else:
            return {'response': 'failure', 'message': 'Bad Input'}, 400


class FetchRoleSpecializations(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        if kwargs['role_name'] != 'undefined':
            result = pathfinder_service.fetch_role_specialization(
                kwargs['candidate_id'], kwargs['role_name'], kwargs['tenant_id'],
                kwargs['ds_service'], kwargs['uow']
            )
            if result['response'] is False:
                return {'response': 'failure', 'message': result['message']}, 202
            return result, 200
        else:
            return {'response': False, 'message': 'Bad Input'}, 400


class ExpressInterestRole(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.ExpressInterestRoleSchema()
            payload = schema.load(request.get_json())
            role_name_result = pathfinder_service.role_name_by_role_id(payload['role_id'], kwargs['uow'])
            role_name = role_name_result[0]
            no_of_jobs = pathfinder_service.fetch_all_jobs_based_on_role(payload['role_id'],
                                                                         kwargs['uow'])

            career_stats = pathfinder_service.fetch_career_stats(
                payload['candidate_id'], payload['role_id'], kwargs['ds_service'],
                kwargs['uow'], kwargs['tenant_id']
            )
            no_of_people_similr_path = career_stats['candidates_on_similar_path']
            no_of_people_in_same_role = career_stats['candidates_on_selected_role']
            skills = pathfinder_service.fetch_role_to_skill_mappings(
                role_name, payload['candidate_id'], kwargs['ds_service'], kwargs['uow'], kwargs['tenant_id']
            )

            current_role = pathfinder_service.fetch_current_role_candidate(payload["candidate_id"], kwargs['uow'])

            result = {"role_name": role_name,
                      "no_of_jobs": no_of_jobs,
                      "no_of_people_similar_path": no_of_people_similr_path,
                      "no_of_people_in_same_role": no_of_people_in_same_role,
                      "skills": skills,
                      "current_role": current_role}

            check_candidate_career_interest = pathfinder_service.check_candidate_interested_career_path_by_id(
                payload['candidate_id'],
                payload['role_id'],
                kwargs['uow']
            )
            if check_candidate_career_interest['response'] is False:
                interest_response = pathfinder_service.send_express_interest(
                    payload['candidate_id'], payload['role_id'], role_name,
                    kwargs['rules_service'], kwargs['tenant_id']
                )
                if interest_response['status']:
                    cmd = pathfinder_commands.ExpressInterestRole(
                        **payload
                    )
                    message_bus.handle(cmd)
                    return {'response': 'success', 'result': result}, 201
                else:
                    {'response': 'failure', 'message': interest_response['message']}, 202
            else:
                return {'response': 'failure', 'message': 'Candidate has already expressed interest'}, 202
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        except Exception as err:
            return {'response': 'failure', 'message': 'Something went wrong'}, 500


class FetchInterestedCareerPath(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.fetch_interested_roles(kwargs['candidate_id'], kwargs['uow'])
        if result['response'] is False:
            return result, 202
        else:
            return result, 200


class BookmarkCareerPath(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.BookmarkCareerPathSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400

        no_of_jobs = pathfinder_service.fetch_all_jobs_based_on_role(payload['role_id'],
                                                                     kwargs['uow'])

        career_stats = pathfinder_service.fetch_career_stats(
            payload['candidate_id'], payload['role_id'], kwargs['ds_service'],
            kwargs['uow'], kwargs['tenant_id']
        )
        no_of_people_similr_path = career_stats['candidates_on_similar_path']
        no_of_people_in_same_role = career_stats['candidates_on_selected_role']
        skills = pathfinder_service.fetch_role_to_skill_mappings(
            payload['role_name'], payload['candidate_id'],
            kwargs['ds_service'], kwargs['uow'], kwargs['tenant_id']
        )

        current_role = pathfinder_service.fetch_current_role_candidate(payload["candidate_id"], kwargs['uow'])
        result = {"no_of_jobs": no_of_jobs,
                  "no_of_people_similar_path": no_of_people_similr_path,
                  "no_of_people_in_same_role": no_of_people_in_same_role,
                  "skills": skills,
                  "current_role": current_role}
        cmd = pathfinder_commands.BookmarkCareerPath(
            **payload
        )

        message_bus.handle(cmd)
        return {'response': 'success', 'result': result}, 201

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def delete(self, *args, **kwargs):
        if kwargs.get('career_path_id', False) is not False:
            bookmark_exists = pathfinder_service.is_bookmark_career_path_exists(kwargs['career_path_id'], kwargs['uow'])
            if bookmark_exists:
                # delete bookmark implementation goes here
                fetch_career_path_data = pathfinder_service.fetch_career_path_data_by_id(kwargs['career_path_id'],
                                                                                         kwargs['uow'])
                no_of_jobs = pathfinder_service.fetch_all_jobs_based_on_role(
                    str(fetch_career_path_data['result']['role_id']), kwargs['uow'])

                career_stats = pathfinder_service.fetch_career_stats(
                    fetch_career_path_data['result']['candidate_id'],
                    str(fetch_career_path_data['result']['role_id']),
                    kwargs['ds_service'], kwargs['uow'], kwargs['tenant_id']
                )
                no_of_people_similr_path = career_stats['candidates_on_similar_path']
                no_of_people_in_same_role = career_stats['candidates_on_selected_role']
                skills = pathfinder_service.fetch_role_to_skill_mappings(
                    fetch_career_path_data['result']['role_name'],
                    fetch_career_path_data['result']['candidate_id'],
                    kwargs['ds_service'], kwargs['uow'], kwargs['tenant_id']
                )

                current_role = pathfinder_service.fetch_current_role_candidate(
                    fetch_career_path_data['result']["candidate_id"], kwargs['uow'])
                result = {"candidate_id": fetch_career_path_data['result']['candidate_id'],
                          "role_id": str(fetch_career_path_data['result']['role_id']),
                          "role_name": fetch_career_path_data['result']["role_name"],
                          "no_of_jobs": no_of_jobs,
                          "no_of_people_similar_path": no_of_people_similr_path,
                          "no_of_people_in_same_role": no_of_people_in_same_role,
                          "skills": skills,
                          "current_role": current_role}

                cmd = pathfinder_commands.DeleteBookmarkCareerPath(
                    kwargs['career_path_id']
                )
                message_bus.handle(cmd)
                return {'response': 'success', 'result': result, 'message': 'Bookmark removed.'}, 200
            else:
                return {'response': 'failure', 'message': 'Bookmark does not exists.'}, 400
        else:
            return {'response': 'failure', 'message': 'Career path id is required'}, 400


class FetchBookmarkedCareerPath(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        result = pathfinder_service.fetch_bookmarked_career_path(
            kwargs['candidate_id'], kwargs['ds_service'], kwargs['uow']
        )
        if result['response'] is False:
            return result, 202
        else:
            return result, 200


class FetchCareerStats(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        if kwargs['role_id'] != 'undefined':
            result = pathfinder_service.fetch_career_stats(
                kwargs['candidate_id'], kwargs['role_id'], kwargs['ds_service'], kwargs['uow'], kwargs['tenant_id']
            )
            if result['response'] is False:
                return result, 202
            else:
                return result, 200
        else:
            return {'response': False, 'message': 'Bad Input'}, 400


class RevokeInterestCareerPath(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.RevokeInterestCareerPathSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        cmd = pathfinder_commands.RevokeInterestCareerPath(
            **payload
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class FetchCourses(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        if kwargs['skill'] != 'undefined':
            result = pathfinder_service.fetch_courses_by_skill(kwargs['skill'], kwargs['uow'])
            if result['response'] is False:
                return result, 202
            else:
                return result, 200
        else:
            return {'response': False, 'message': 'Bad Input'}, 400

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        result = pathfinder_service.fetch_courses_with_list_of_skills(request.get_json(), kwargs['uow'])
        if result['response'] is False:
            return result, 202
        else:
            return result, 200


class FetchInProgressCourses(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        try:
            result = pathfinder_service.fetch_in_progress_courses(kwargs['candidate_id'], kwargs['uow'])
            return get_response(result), 200
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500


class FetchCompletedCourses(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        try:
            result = pathfinder_service.fetch_completed_courses(kwargs['candidate_id'], kwargs['uow'])
            return get_response(result), 200
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500


class AddInterestedCourses(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.AddInterestedCoursesSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        check_course = pathfinder_service.check_interested_course(payload, kwargs['uow'])
        if check_course:
            cmd = pathfinder_commands.CandidateCourses(
                **payload
            )
            message_bus.handle(cmd)
            return {'response': 'success'}, 201
        return {'response': 'failure', 'message': 'Course already marked Interested'}, 202


class MarkCourseCompleted(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def put(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.MarkCourseCompletedSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        check_course = pathfinder_service.check_completed_course(payload, kwargs['uow'])
        if check_course:
            cmd = pathfinder_commands.MarkCourse(
                **payload
            )
            message_bus.handle(cmd)
            return {'response': 'success'}, 201
        return {'response': 'failure', 'message': 'Course already completed'}, 202


class CoursesSkills(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.CourseSkillsSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400

        candidate_skills = pathfinder_service.get_skills_by_id_type(kwargs['uow'], payload['candidate_id'])
        if len(candidate_skills) >= 45:
            return {'response': 'failure', 'message': 'Limit exceeded: Max 45 skills allowed.'}, \
                   400

        check_skill = pathfinder_service.check_course_skills(payload, kwargs['uow'])
        if check_skill:
            cmd = pathfinder_commands.AddSkillCourse(
                **payload
            )
            message_bus.handle(cmd)
            return {'response': 'success', 'message': 'Skill added to course'}, 201
        return {'response': 'failure', 'message': 'Skill already exists'}, 202

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def delete(self, *args, **kwargs):
        cmd = pathfinder_commands.DeleteSkillCourse(
            **request.get_json()
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 200


class CandidateRoleSkills(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.CandidateRoleSkillsSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        cmd = pathfinder_commands.UpsertCandidateRoleSkills(
            **payload
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class PreferenceIngestionResource(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.PreferencesIngestionSchema()
            payload = request.get_json()
            preference_payload = schema.load(payload)
            preference_payload.pop("event_payload", None)
            processed_payload = pathfinder_service.prepare_preferences_ingestion_data(schema.load(preference_payload), kwargs['uow'])
            cmd = pathfinder_commands.UpsertPreferences(
                **processed_payload
            )
            message_bus.handle(cmd)
            return get_response('success'), 201
        except ValidationError as err:
            return get_response(None, err.messages, 4000, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', 4000, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), \
                   500


class SkillIngestionResource(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.SkillWriteSchema()
            payload = schema.load(request.get_json(), partial=('id',))
            pathfinder_service.prepare_candiate_skill_ingestion_payload(payload)
            candidate_skills = pathfinder_service.get_skills_by_id_type(kwargs['uow'], payload['candidate_id'])

            if len(candidate_skills) >= 45:
                raise TdpException(TdpErrorMessage.SKILL_LIMIT_EXCEED, TdpErrorCode.SKILL_LIMIT_EXCEED)

            cmd = pathfinder_commands.UpsertSkill(**payload)
            message_bus.handle(cmd)
            results = pathfinder_service.fetch_specific_skill([payload], kwargs['uow'])
            return get_response(results), 201

        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def delete(self, *args, **kwargs):
        try:
            payload = request.get_json()
            cmd = pathfinder_commands.DeleteCandidateSkill(**payload)
            message_bus.handle(cmd)
            return {'response': 'success', 'message': 'Candidate skill record deleted successfully'}, 200
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            payload = request.get_json()
            result = pathfinder_service.get_skills_by_skill_id(payload['cand_skill_id'], kwargs['uow'])
            if not result:
                return {'response': 'failure', 'msg': 'Candidate skill record not found'}, 202
            return {'response': 'success', 'results': result}, 200
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def put(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.SkillWriteSchema()
            json_data = request.get_json()
            query_result = pathfinder_service.get_primary_id_using_unique_ident(DbTables.CANDIDATE_SKILL,
                                                                                DbColumns.CAND_SKILL_ID,
                                                                                json_data.get(
                                                                                    DbColumns.CAND_SKILL_ID, ''),
                                                                                kwargs['uow'])
            json_data['id'] = str(query_result.id)
            payload = schema.load(json_data)
            cmd = pathfinder_commands.UpdateSkill(
                **payload
            )
            message_bus.handle(cmd)
            return {'response': 'success', 'message': 'Candidate skill record updated successfully'}, 201
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400


class CertificationIngestionResource(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.CertificationWriteSchema()
            payload = schema.load(request.get_json(), partial=('id',))
            pathfinder_service.prepare_certificate_ingestion_payload(payload)
            cmd = pathfinder_commands.UpsertCandidateCertificate(
                **payload
            )
            message_bus.handle(cmd)
            results = pathfinder_service.fetch_specific_certification(payload, kwargs['minio'], kwargs['uow'])
            return get_response(results), 201

        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def delete(self, *args, **kwargs):
        try:
            payload = request.get_json()
            cmd = pathfinder_commands.DeleteCandidateCert(**payload)
            message_bus.handle(cmd)
            return {'response': 'success', 'message': 'Candidate certificate record deleted successfully'}, 200
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            payload = request.get_json()
            result = pathfinder_service.get_certificate_details_by_cert_id(payload['cand_cert_id'], kwargs['uow'])
            if not result:
                return {'response': 'failure', 'msg': 'Candidate Certificate record not found'}, 202
            return {'response': 'success', 'results': result}, 200
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def put(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.CertificationWriteSchema()
            json_data = request.get_json()
            query_result = pathfinder_service.get_primary_id_using_unique_ident(DbTables.CANDIDATE_CERTIFICATE,
                                                                                DbColumns.CAND_CERT_ID,
                                                                                json_data.get(DbColumns.CAND_CERT_ID,
                                                                                              ''),
                                                                                kwargs['uow'])
            json_data['id'] = str(query_result.id)
            payload = schema.load(json_data)
            pathfinder_service.prepare_certificate_ingestion_payload(payload)
            cmd = pathfinder_commands.UpdateCandidateCertificate(
                **payload
            )
            message_bus.handle(cmd)
            return {'response': 'success', 'message': 'Candidate certificate record updated successfully'}, 201
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400


class ProjectCandidateIngestionResource(Resource):
    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.ProjectCandidateWriteSchema()
            payload = schema.load(request.get_json(), partial=('id','project_name'))
            processed_payload, error = pathfinder_service.prepare_project_candidate_ingestion_payload(payload, kwargs['uow'])
            if error:
                return {'response': False, 'message': error}, 202
            cmd = pathfinder_commands.UpsertCandidateProject(
                **processed_payload
            )
            message_bus.handle(cmd)
            return get_response('success'), 201

        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def delete(self, *args, **kwargs):
        try:
            payload = request.get_json()
            cmd = pathfinder_commands.DeleteCandidateProject(**payload)
            message_bus.handle(cmd)
            return {'response': 'success', 'message': 'Candidate project record deleted successfully'}, 200
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            payload = request.get_json()
            result = pathfinder_service.get_project_details_by_project_id(payload['cand_proj_id'], kwargs['uow'])
            if not result:
                return {'response': 'failure', 'msg': 'Candidate project record not found'}, 202
            return {'response': 'success', 'results': result}, 200
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def put(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.ProjectCandidateWriteSchema()
            json_data = request.get_json()
            query_result = pathfinder_service.get_primary_id_using_unique_ident(DbTables.CANDIDATE_PROJECT,
                                                                                DbColumns.CAND_PROJ_ID,
                                                                                json_data.get(
                                                                                    DbColumns.CAND_PROJ_ID, ''),
                                                                                kwargs['uow'])
            json_data['id'] = str(query_result.id)
            payload = schema.load(json_data, partial=('id', 'project_name'))
            processed_payload, error = pathfinder_service.prepare_project_candidate_ingestion_payload(payload,
                                                                                                      kwargs['uow'],
                                                                                                      True)
            if error:
                return {'response': False, 'message': error}, 202
            cmd = pathfinder_commands.UpdateCandidateProject(
                **processed_payload
            )
            message_bus.handle(cmd)
            return {'response': 'success', 'message': 'Candidate project record updated successfully'}, 201
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400


class VisaDetailsIngestionResource(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.VisaDetailsWriteSchema()
            payload = schema.load(request.get_json(), partial=("id",))
            time.sleep(1)
            if not payload.get('cand_visa_id',''):
                payload['cand_visa_id'] = ''

            cmd = pathfinder_commands.UpsertVisaDetails(
                **payload
            )
            message_bus.handle(cmd)
            results = pathfinder_service.fetch_specific_visa(payload, kwargs['uow'])
            return get_response(results), 201

        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def delete(self, *args, **kwargs):
        try:
            payload = request.get_json()
            cmd = pathfinder_commands.DeleteCandidateVisa(**payload)
            message_bus.handle(cmd)
            return {'response': 'success', 'message': 'Candidate visa record deleted successfully'}, 200
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            payload = request.get_json()
            result = pathfinder_service.get_visa_details_by_visa_id(payload['cand_visa_id'], kwargs['uow'])
            if not result:
                return {'response': 'failure', 'msg': 'Candidate Visa record not found'}, 202
            return {'response': 'success', 'results': result}, 200
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def put(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.VisaDetailsWriteSchema()
            json_data = request.get_json()
            query_result = pathfinder_service.get_primary_id_using_unique_ident(DbTables.CANDIDATE_VISA,
                                                                                DbColumns.CAND_VISA_ID,
                                                                                json_data.get(DbColumns.CAND_VISA_ID, ''),
                                                                                kwargs['uow'])
            json_data['id'] = str(query_result.id)
            payload = schema.load(json_data)
            cmd = pathfinder_commands.UpdateVisaDetails(
                **payload
            )
            message_bus.handle(cmd)
            return {'response': 'success', 'message': 'Candidate visa record updated successfully'}, 201
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400


class WorkExperienceIngestionResource(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.WorkExperienceWriteSchema()
            payload = schema.load(request.get_json(), partial=('id', 'current_working_status'))
            if not payload.get('current_working_status', False):
                payload['current_working_status'] = False
            if not payload.get('cand_work_exp_id', ''):
                payload['cand_work_exp_id'] = ''

            pathfinder_service.replace_location_with_location_id(payload, kwargs['uow'])
            if 'organisation' in payload.keys():
                del payload['organisation']
            cmd = pathfinder_commands.UpsertWorkExperience(
                **payload
            )
            message_bus.handle(cmd)
            results = pathfinder_service.fetch_specific_work_experience(payload, kwargs['uow'])
            return get_response(results), 201

        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def delete(self, *args, **kwargs):
        try:
            payload = request.get_json()
            cmd = pathfinder_commands.DeleteCandidateWorkExperience(**payload)
            message_bus.handle(cmd)
            return {'response': 'success', 'message': 'Candidate work experience record deleted successfully'}, 200
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            payload = request.get_json()
            result = pathfinder_service.get_work_experience_by_work_exp_id(payload['cand_work_exp_id'], kwargs['uow'])
            if not result:
                return {'response': 'failure', 'msg': 'Candidate Work experience record not found'}, 202
            return {'response': 'success', 'results': result}, 200
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def put(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.WorkExperienceWriteSchema()
            json_data = request.get_json()
            query_result = pathfinder_service.get_primary_id_using_unique_ident(DbTables.CANDIDATE_WORK_EXP,
                                                                                DbColumns.CAND_WORK_EXP_ID,
                                                                                json_data.get(
                                                                                    DbColumns.CAND_WORK_EXP_ID, ''),
                                                                                kwargs['uow'])
            json_data['id'] = str(query_result.id)
            payload = schema.load(json_data)
            if not payload.get('current_working_status', False):
                payload['current_working_status'] = False

            pathfinder_service.replace_location_with_location_id(payload, kwargs['uow'])
            if 'organisation' in payload.keys():
                del payload['organisation']
            cmd = pathfinder_commands.UpdateWorkExperience(
                **payload
            )
            message_bus.handle(cmd)
            return {'response': 'success', 'message': 'Candidate work experience record updated successfully'}, 201
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400


class EducationIngestionResource(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.EducationWriteSchema()
            payload = schema.load(request.get_json(), partial=('id',))
            if not payload.get('cand_education_id',''):
                payload['cand_education_id'] = ''
            pathfinder_service.replace_location_with_location_id(payload, kwargs['uow'])
            cmd = pathfinder_commands.UpsertEducation(
                **payload
            )
            message_bus.handle(cmd)
            results = pathfinder_service.fetch_specific_education(payload, kwargs['uow'])
            return get_response(results), 201

        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def delete(self, *args, **kwargs):
        try:
            payload = request.get_json()
            cmd = pathfinder_commands.DeleteCandidateEducation(**payload)
            message_bus.handle(cmd)
            return {'response': 'success', 'message': ' Candidate Education record deleted successfully'}, 200
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            payload = request.get_json()
            result = pathfinder_service.get_education_details_by_education_id(payload['cand_education_id'], kwargs['uow'])
            if not result:
                return {'response': 'failure', 'msg': 'Candidate Education record not found'}, 202
            return {'response': 'success', 'results': result}, 200
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def put(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.EducationWriteSchema()
            json_data = request.get_json()
            query_result = pathfinder_service.get_primary_id_using_unique_ident(DbTables.CANDIDATE_EDUCATION,
                                                                                DbColumns.CAND_EDUCATION_ID,
                                                                                json_data.get(
                                                                                    DbColumns.CAND_EDUCATION_ID, ''),
                                                                                kwargs['uow'])
            json_data['id'] = str(query_result.id)
            payload = schema.load(json_data)
            pathfinder_service.replace_location_with_location_id(payload, kwargs['uow'])
            cmd = pathfinder_commands.UpdateEducation(
                **payload
            )
            message_bus.handle(cmd)
            return {'response': 'success', 'message': 'Candidate education record updated successfully'}, 201
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400


class ApplicationsIngestionResource(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def post(self, *args, **kwargs):
        try:
            if kwargs.get('iwo'):
                print("applications api triggered from iwo")
            schema = pathfinder_validations.ApplicationsIngestionSchema()
            payload = schema.load(request.get_json())

            pathfinder_service.prepare_application_ingestion_payload(payload)
            if payload['application_status'] == 'applied' or \
                    payload['application_status'] == 'withdraw':
                cmd = pathfinder_commands.UpsertApplicationsIngestion(
                    **payload
                )
                message_bus.handle(cmd)
                return get_response(None), 201
            return get_response(None, "application status isn't applied or withdraw"), 201
        except ValidationError as err:
            return get_response(None, err.messages, 4000, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', 4000, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), \
                   500


class ProfileAnalysisResource(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            profile_type = request.args.get("profile_type", None)
            start_date = request.args.get("start_date", None)
            end_date = request.args.get("end_date", None)
            location = request.args.get("location", None)
            project = request.args.get("project", None)
            search_query = request.args.get("search_query", None)
            sort = request.args.get("sort", None)
            result = dashboard_service.fetch_profile_analysis(
                kwargs['uow'], profile_type, start_date, end_date, location, project,search_query, sort, kwargs['minio'])
            # if not result:
            #     return get_response(None, "Not able to get results", 202, False), 202
            # else:
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            print(err)
            return get_response('failure', 'Something went wrong', 5000, False), 500


class OrganisationPreferenceResource(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            start_date = request.args.get("start_date", None)
            end_date = request.args.get("end_date", None)
            location = request.args.get("location", None)
            project = request.args.get("project", None)
            result = dashboard_service.fetch_organisation_preference(
                kwargs['entity'], kwargs['uow'], start_date, end_date, location, project)
            # if not result:
            #     return get_response(None, "Not able to get results", 202, False), 202
            # else:
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            return get_response('failure', 'Something went wrong', 5000, False), 500


class OrganisationPreferenceCandidateResource(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            start_date = request.args.get("start_date", None)
            end_date = request.args.get("end_date", None)
            location = request.args.get("location", None)
            project = request.args.get("project", None)
            preference_name = kwargs.get("preference_name")
            encoded_preference_name = preference_name.replace("$", "/")
            search_query = request.args.get("search_query", None)
            sort = request.args.get("sort",None)
            result = dashboard_service.fetch_organisation_preference_candidates(
                kwargs['entity'], encoded_preference_name, kwargs['uow'],
                start_date, end_date, location, project,search_query, sort, kwargs['minio']
            )
            # if not result:
            #     return get_response(None, "Not able to get results", 202, False), 202
            # else:
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            return get_response('failure', 'Something went wrong', 5000, False), 500


class TopTrendingSkillsDashboard(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            start_date = request.args.get("start_date", None)
            end_date = request.args.get("end_date", None)
            location = request.args.get("location", None)
            project = request.args.get("project", None)
            result = dashboard_service.fetch_all_skill_trends(
                kwargs['uow'], start_date, end_date, location, project
            )
            # if not result:
            #     return get_response(None, "Not able to get results", 202, False), 202
            # else:
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            return get_response('failure', 'Something went wrong', 5000, False), 500


class TopTrendingSkillsCandidatesDashboard(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            start_date = request.args.get("start_date", None)
            end_date = request.args.get("end_date", None)
            location = request.args.get("location", None)
            project = request.args.get("project", None)
            skill_name = kwargs.get("skill_name")
            search_query = request.args.get("search_query", None)
            result = dashboard_service.fetch_skill_trend_based_candidates(
                kwargs['uow'],
                skill_name,
                start_date,
                end_date,
                location,
                project,
                search_query,
                kwargs['minio']
            )
            # if not result:
            #     return get_response(None, "Not able to get results", 202, False), 202
            # else:
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            return get_response('failure', 'Something went wrong', 5000, False), 500


class ProfileStrengthDistribution(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            start_date = request.args.get("start_date", None)
            end_date = request.args.get("end_date", None)
            location = request.args.get("location", None)
            project = request.args.get("project", None)
            profile_strength = request.args.get("profile_strength", None)
            search_query = request.args.get("search_query", None)
            sort = request.args.get("sort", None)
            result = dashboard_service.fetch_profile_strength_distribution(
                kwargs['uow'], start_date, end_date, location, project, profile_strength,search_query,sort, kwargs['minio']
            )
            # if not result:
            #     return get_response(None, "Not able to get results", 202, False), 202
            # else:
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            return get_response('failure', 'Something went wrong', 5000, False), 500


class InDemandSkillsSpecializations(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            start_date = request.args.get("start_date", None)
            end_date = request.args.get("end_date", None)
            location = request.args.get("location", None)
            project = request.args.get("project", None)
            skill_interest = request.args.get("skill_interest", None)
            search_query = request.args.get("search_query", None)
            result = dashboard_service.fetch_interested_skills_specializations(
                kwargs['uow'],
                start_date, end_date, location, project, skill_interest,search_query, kwargs['minio']
            )
            # if not result:
            #     return get_response(None, "Not able to get results", 202, False), 202
            # else:
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            return get_response('failure', 'Something went wrong', 5000, False), 500


class ExpressInterestedSpecialization(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            start_date = request.args.get("start_date", None)
            end_date = request.args.get("end_date", None)
            location = request.args.get("location", None)
            project = request.args.get("project", None)
            specialization = request.args.get("specialization", None)
            search_query = request.args.get("search_query", None)
            result = dashboard_service.fetch_user_interested_specializations(
                kwargs['ds_service'], kwargs['uow'],
                start_date, end_date, location, project, specialization,search_query,kwargs['minio']
            )
            # if not result:
            #     return get_response(None, "Not able to get results", 202, False), 202
            # else:
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            return get_response('failure', 'Something went wrong', 5000, False), 500


class SmartJobsAnalysis(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            start_date = request.args.get("job_start_date", None)
            end_date = request.args.get("job_end_date", None)
            location = request.args.get("location", None)
            project = request.args.get("project", None)
            headers = request.headers
            result = dashboard_service.fetch_smart_jobs_list(
                kwargs['uow'],
                kwargs['rules_service'],
                start_date,
                end_date,
                location,
                project,
                headers
            )
            # if not result:
            #     return get_response(None, "Not able to get results", 202, False), 202
            # else:
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            return get_response('failure', 'Something went wrong', 5000, False), 500


class CareerPathProgressionDashboard(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            start_date = request.args.get("start_date", None)
            end_date = request.args.get("end_date", None)
            location = request.args.get("location", None)
            project = request.args.get("project", None)
            choosen_career_path = request.args.get("choosen_career_path", None)
            search_query = request.args.get("search_query", None)
            result = dashboard_service.fetch_career_path_choosen(
                kwargs['uow'],
                start_date, end_date, location, project, choosen_career_path,search_query,kwargs['minio']
            )
            # if not result:
            #     return get_response(None, "Not able to get results", 202, False), 202
            # else:
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            return get_response('failure', 'Something went wrong', 5000, False), 500


class UserSelectedCareerPath(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            #start_date = request.args.get("start_date", None)
            #end_date = request.args.get("end_date", None)
            #location = request.args.get("location", None)
            #project = request.args.get("project", None)
            selected_career_path = request.args.get("selected_career_path", None)
            search_query = request.args.get("search_query", None)
            sort = request.args.get("sort", None)
            result = dashboard_service.fetch_user_selected_career_paths(
                kwargs['uow'], selected_career_path, search_query, sort, kwargs['minio'])
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            print(err)
            return get_response('failure', 'Something went wrong', 5000, False), 500


class NewCareerPathCreated(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            #start_date = request.args.get("start_date", None)
            #end_date = request.args.get("end_date", None)
            #location = request.args.get("location", None)
            #project = request.args.get("project", None)
            new_career_path = request.args.get("new_career_path", None)
            search_query = request.args.get("search_query", None)
            sort = request.args.get("sort", None)
            result = dashboard_service.fetch_created_new_paths(
                kwargs['uow'], new_career_path, search_query, sort, kwargs['minio']
            )
            # if not result:
            #     return get_response(None, "Not able to get results", 202, False), 202
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            return get_response('failure', 'Something went wrong', 5000, False), 500


class InDemandSkillsAddedByUser(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            skill_name = request.args.get("skill_name", None)
            search_query = request.args.get("search_query", None)
            result = dashboard_service.fetch_in_demand_skill_added_by_user(
                kwargs['uow'], skill_name, search_query, kwargs['minio']
            )
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            return get_response('failure', 'Something went wrong', 5000, False), 500


class NewSpecialization(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            specialization = request.args.get("specialization", None)
            result = dashboard_service.fetch_new_specializations(
                kwargs['uow'], kwargs['ds_service'], specialization,kwargs['minio']
            )
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            return get_response('failure', 'Something went wrong', 5000, False), 500

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def post(self, *args, **kwargs):
        try:
            specialization = request.args.get("specialization", None)
            skill_set = request.get_json().get('skill_set', [])
            ##skill_set = [__each.split("skill_set=")[-1].replace("+"," ") for __each in unquote(request.data.decode()).split("&")] if request.data else []
            result = dashboard_service.fetch_specializations(
                kwargs['uow'], kwargs['ds_service'], specialization, skill_set, kwargs['minio']
            )
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            return get_response('failure', 'Something went wrong', 5000, False), 500


class SmartJobsdetailview(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            start_date = request.args.get("job_start_date", None)
            end_date = request.args.get("job_end_date", None)
            location = request.args.get("location", None)
            project = request.args.get("project", None)
            headers = request.headers
            status = request.args.get("status", None)
            job = request.args.get("job", None)
            search_query = request.args.get("search_query", None)
            sort = request.args.get("sort", None)
            result = dashboard_service.fetch_smart_jobs_details_service(
                kwargs['uow'], kwargs['rules_service'], status, start_date, end_date, location, project, headers, job,search_query, sort, kwargs['minio']
            )
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            return get_response('failure', 'Something went wrong', 5000, False), 500


class SmartJobsApplieddetailview(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            start_date = request.args.get("job_start_date", None)
            end_date = request.args.get("job_end_date", None)
            location = request.args.get("location", None)
            project = request.args.get("project", None)
            headers = request.headers
            status = request.args.get("status", None)
            job = request.args.get("job", None)
            search_query = request.args.get("search_query", None)
            sort = request.args.get("sort", None)
            result = dashboard_service.fetch_smart_jobs_applied_details_service(
                kwargs['uow'], kwargs['rules_service'], status, start_date, end_date, location, project, headers, job, search_query, sort, kwargs['minio']
            )
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            return get_response('failure', 'Something went wrong', 5000, False), 500


class TotalFilledSmartJobs(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            start_date = request.args.get("job_start_date", None)
            end_date = request.args.get("job_end_date", None)
            location = request.args.get("location", None)
            project = request.args.get("project", None)
            headers = request.headers
            job = request.args.get("job", None)
            search_query = request.args.get("search_query", None)
            sort = request.args.get("sort", None)
            result = dashboard_service.fetch_filled_smart_jobs_details_service(
                kwargs['uow'], kwargs['rules_service'], start_date, end_date, location, project, headers, job, search_query, sort, kwargs['minio']
            )
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            return get_response('failure', 'Something went wrong', 5000, False), 500


class TotalHotJobsDetails(Resource):

    @fetch_tenant(
        uow=message_bus.uow,
        elastic=message_bus.elastic,
        queue_conn=message_bus.queue_conn,
        ds_service=message_bus.ds_service,
        rules_service=message_bus.rules_service)
    def get(self, *args, **kwargs):
        try:
            start_date = request.args.get("job_start_date", None)
            end_date = request.args.get("job_end_date", None)
            location = request.args.get("location", None)
            job = request.args.get("job", None)
            search_query = request.args.get("search_query", None)
            sort = request.args.get("sort", None)
            result = dashboard_service.fetch_hot_smart_jobs_details_service(
                kwargs['uow'], kwargs['rules_service'], start_date, end_date, location, job, search_query, sort, kwargs['minio']
            )
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            rollbar.report_exc_info()
            return get_response('failure', 'Something went wrong', 5000, False), 500


class CustomGradeSubGradeIngestionResource(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def post(self, *args, **kwargs):
        try:
            _payload = request.get_json()
            if 'entity' not in _payload:
                raise CustomException({"entity": ["missing required field"]}, TdpErrorCode.INPUT_VALIDATION.value)

            if _payload['entity'] == 'custom_data_grade_range':
                schema = pathfinder_validations.CustomGradeIngestionSchema()
                payload = schema.load(request.get_json())
                data = pathfinder_service.prepare_job_grade_ingestion_data(payload, kwargs['uow'])
                cmd = pathfinder_commands.UpsertGradeIngestion(**data)
            elif _payload['entity'] == 'custom_data_sub_grade_range':
                schema = pathfinder_validations.CustomSubGradeIngestionSchema()
                payload = schema.load(request.get_json())
                data = pathfinder_service.prepare_job_subgrade_ingestion_data(payload, kwargs['uow'])
                cmd = pathfinder_commands.UpsertSubGradeIngestion(**data)
            else:
                raise TdpException(TdpErrorMessage.UNKNOWN_ENTITY, TdpErrorCode.UNKNOWN_ENTITY)

            message_bus.handle(cmd)
            return get_response(None, "Custom Data updated."), 201

        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500


class CustomJobDataIngestionResource(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def post(self, *args, **kwargs):
        """
        This endpoint can be used for updating custom data
        Expected payload example :
        {
            "entity": "custom_data_job_function",
            "update_items": [
                {
                    "handler": "update_job_function_id",
                    "data": {
                        "job_id": "REQ-008",
                        "jobfamily_id": "JF2",
                        "job_title": "Program Director"
                    }
                }
            ]
        }
        """
        try:
            schema = pathfinder_validations.CustomJobIngestionSchema()
            payload = schema.load(request.get_json())
            if payload["entity"] == "custom_data_job_function":
                for item in payload["update_items"]:
                    handler = item["handler"]
                    data = item["data"]
                    cmd = eval("pathfinder_service.{}(data, kwargs['uow'])".format(handler))
                    message_bus.handle(cmd)
                return get_response(None, "Custom Data Job function updated."), 201
            else:
                raise TdpException(TdpErrorMessage.UNKNOWN_ENTITY, TdpErrorCode.UNKNOWN_ENTITY)
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), 500


class DataSharingResource(Resource):
    """
    API for fetching data from our database through Hasura GraphQL end point
    """
    def post(self, *args, **kwargs):
        payload = request.get_json()
        headers_dict = {'content-type': request.headers.get('Content-Type', None),
                        'hasura-secret-key': request.headers.get('Hasura-Secret-Key', None)}
        if headers_dict['hasura-secret-key'] is None:
            return {'response': 'failure', 'msg': 'request header error'}, 401
        table_name = kwargs.get('table_name')
        try:
            result = pathfinder_service.get_data_through_graphql_endpoint(headers_dict, table_name, payload)
        except Exception as e:
            return {'response': 'failure', 'msg': str(e)}, 202
        if not result[0]:
            if result[1] == 401:
                return {'response': 'failure', 'msg': 'invalid admin token'}, 202
            elif result[1] == 404:
                return {'response': 'failure', 'msg': 'table not found'}, 202
            elif result[1] == 422:
                return {'response': 'failure', 'msg': f'wrong payload entered - {result[2]}'}, 202
            elif result[1] == 500:
                return {'response': 'failure', 'msg': 'Empty dataframe/ invalid date format'}, 202
            else:
                return {'response': 'failure', 'msg': 'graphql error'}, 202
        return {'response': 'success', 'count': len(result[1]), 'data': result[1]}, 200


class InterestedJobRead(Resource):
    """
    API for fetching interested jobs of corresponding candidate
    """
    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    @login_required
    def get(self, *args, **kwargs):
        try:
            result = pathfinder_service.list_interested_jobs_and_check_availability(
                kwargs['candidate_id'],
                kwargs['uow'],
                kwargs['rules_service'],
                kwargs['tenant_id']
            )
            return get_response(result), 200
        except ValidationError as err:
            return get_response(None, err.messages, TdpErrorCode.BAD_REQUEST.value, False), 400
        except (TdpException, CustomException) as err:
            return get_response(None, err.messages, err.code, False), 202
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', TdpErrorCode.BAD_REQUEST.value, False), 400
        except Exception as err:
            print(err)
            return get_response('failure', 'Something went wrong', 5000, False), 500


class ApplicationsTemp(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.ApplicationsWriteSchema()
            payload = schema.load(request.get_json())
            request_data = payload
            tenant_access_control = TenantAccessController(kwargs['tenant_id'])

            project_mngr_count = pathfinder_service.get_project_manager_count(payload['candidate_id'],
                                                                              payload['job_id'],
                                                                              kwargs['uow'])
            if project_mngr_count > 1:
                return {'response': 'success'}, 201

            result = pathfinder_service.check_job_application(request_data, 'applied', kwargs['uow'])
            if result:

                notification_response = pathfinder_service.send_job_notification(
                    payload['candidate_id'], payload['job_id'], 'applied',
                    kwargs['rules_service'], kwargs['tenant_id']
                )
                if notification_response['status']:
                    cmd = pathfinder_commands.CreateApplications(
                        **request_data
                    )
                    message_bus.handle(cmd)

                    return {'response': 'success'}, 201

                else:
                    return {'response': 'success', 'message': notification_response['message']}, 202
            else:
                return {'response': False, 'message': 'Candidate has already applied for the Job'}, 202
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        except Exception as ex:
            return {'response': 'failure', 'message': 'Something went wrong'}, 500


class LineManagerApprovalTemp(Resource):

    @fetch_tenant(uow=message_bus.uow, elastic=message_bus.elastic, queue_conn=message_bus.queue_conn,
                  ds_service=message_bus.ds_service, rules_service=message_bus.rules_service)
    def post(self, *args, **kwargs):
        try:
            schema = pathfinder_validations.LineManagerApprovalApplication()
            payload = schema.load(request.get_json())
            tenant_access_control = TenantAccessController(kwargs['tenant_id'])
            is_project_manager_check_required = tenant_access_control.get_project_manager_required_param()
            if is_project_manager_check_required:
                application_status = pathfinder_service.get_job_status(payload['candidate_id'],
                                                                       payload['job_id'], kwargs['uow'])
                if application_status is not None:
                    return {'response': 'success', 'message': 'Your application has been rejected. You would not be '
                                                              'allowed to apply again.'}, 202
            #LM Check
            headers = request.headers
            app_status_response = pathfinder_service.send_application_status(payload['candidate_id'],
                                                                             payload['job_id'],
                                                                             payload['release_date'],
                                                                             payload['rejected_date'],
                                                                             payload['application_status'],
                                                                             payload['rejected'],
                                                                             payload['rejection_reason'],
                                                                             payload['additional_comment'],
                                                                             kwargs['rules_service'],
                                                                             kwargs['tenant_id'])

            if app_status_response['status']:
                return {'response': 'success'}, 201
            else:
                return {'response': 'success', 'message': app_status_response['message']}, 202

        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
