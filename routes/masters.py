# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from flask import request
from flask_restful import Resource, reqparse
from marshmallow import ValidationError
from sqlalchemy.exc import DatabaseError

from bootstrap import masters_bootstrap
from bootstrap.app_response import get_response
from domain.commands import masters_commands
from service_layer.input_validations import master_validations
from tenancy.tenancy_checker import fetch_masters_tenant
from service_layer.services import masters_service
from datetime import date, datetime
from service_layer.controllers.auth_controller import login_required

message_bus = masters_bootstrap.bootstrap()

# certificate add parser
certificate_add_master = reqparse.RequestParser(bundle_errors=True)
certificate_add_master.add_argument("certificate_id", type=str, required=False)
certificate_add_master.add_argument("certificate_name", type=str, required=False)
certificate_add_master.add_argument('issued_by', type=str, required=False)
certificate_add_master.add_argument('certification_url', type=str, required=False)
certificate_add_master.add_argument("skills", type=str, action="append", default=None, nullable=True)
certificate_add_master.add_argument("effective_date", type=lambda x: datetime.strptime(x, "%Y-%m-%d"), required=False, default=None, nullable=True)
certificate_add_master.add_argument("validity", type=lambda x: datetime.strptime(x, "%Y-%m-%d"), required=False, default=None, nullable=True)
certificate_add_master.add_argument("activate", type=bool, required=False, default=None, nullable=True)

# certificate update parser
certificate_update_master = reqparse.RequestParser(bundle_errors=True)
certificate_update_master.add_argument("id", type=str, required=True)
certificate_update_master.add_argument("certificate_id", type=str, required=False)
certificate_update_master.add_argument("certificate_name", type=str, required=False)
certificate_update_master.add_argument('issued_by', type=str, required=False)
certificate_update_master.add_argument('certification_url', type=str, required=False)


class RoleWrite(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    def post(self, *args, **kwargs):
        try:
            schema = master_validations.RoleWriteSchema()
            payload = schema.load(request.get_json())
            processed_payload = masters_service.prepare_role_data_for_write(payload, kwargs['uow'])
            cmd = masters_commands.UpsertRole(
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

    @fetch_masters_tenant(uow=message_bus.uow)
    def put(self, *args, **kwargs):
        try:
            schema = master_validations.RoleUpdateSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        cmd = masters_commands.UpdateRole(
            **payload
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class RoleRead(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    def get(self, role_id, *args, **kwargs):
        if role_id != 'undefined':
            result = masters_service.get_role_by_role_id(role_id, kwargs['uow'], kwargs.get('name'))
            if not result:
                return result, 204
            return result, 200
        else:
            return {'response': False, 'message': 'Bad Input'}, 400


class LocationWrite(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    def post(self, *args, **kwargs):
        try:
            schema = master_validations.LocationWriteSchema()
            payload = schema.load(request.get_json(), partial=('id',))
            processed_payload = masters_service.prepare_location_data_for_write(payload)
            cmd = masters_commands.UpsertLocation(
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

    @fetch_masters_tenant(uow=message_bus.uow)
    def put(self, *args, **kwargs):
        try:
            schema = master_validations.LocationWriteSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        cmd = masters_commands.UpdateLocation(
            **payload
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class LocationRead(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    def get(self, location_id, *args, **kwargs):
        result = masters_service.get_location_by_location_id(location_id, kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'Role not found'}, 204
        return {'response': 'success', 'results': result}, 200


class GradeWrite(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    def post(self, *args, **kwargs):
        try:
            schema = master_validations.GradeWriteSchema()
            payload = schema.load(request.get_json(), partial=('id',))
            # if payload.get('sub_grades', False) is False:
            #     payload['sub_grades'] = []
            cmd = masters_commands.UpsertGrade(
                **payload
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

    @fetch_masters_tenant(uow=message_bus.uow)
    def put(self, *args, **kwargs):
        try:
            schema = master_validations.GradeWriteSchema()
            payload = schema.load(request.get_json(), partial=('sub_grades',))
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        cmd = masters_commands.UpdateGrade(
            **payload
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class GradeRead(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    def get(self, grade_id, *args, **kwargs):
        result = masters_service.get_grade_by_grade_id(grade_id, kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'Grade not found'}, 204
        return {'response': 'success', 'results': result}, 200


class SubGradeWrite(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    def post(self, *args, **kwargs):
        try:
            schema = master_validations.SubGradeWriteSchema()
            payload = schema.load(request.get_json(), partial=('id',))
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        cmd = masters_commands.CreateSubGrade(
            **payload
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201

    @fetch_masters_tenant(uow=message_bus.uow)
    def put(self, *args, **kwargs):
        try:
            schema = master_validations.SubGradeWriteSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        cmd = masters_commands.UpdateSubGrade(
            **payload
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class SubGradeRead(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    def get(self, sub_grade_id, *args, **kwargs):
        result = masters_service.get_sub_grade_by_id(sub_grade_id, kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'Sub-Grade not found'}, 204
        return {'response': 'success', 'results': result}, 200


class AccountWrite(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    def post(self, *args, **kwargs):
        try:
            schema = master_validations.AccountWriteSchema()
            payload = schema.load(request.get_json())
            cmd = masters_commands.UpsertAccount(
                **payload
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

    @fetch_masters_tenant(uow=message_bus.uow)
    def put(self, *args, **kwargs):
        cmd = masters_commands.UpdateAccount(
            **request.get_json()
        )
        message_bus.handle(cmd), 201


class PracticeMasterWrite(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    def post(self, *args, **kwargs):
        try:
            schema = master_validations.PracticeWriteSchema()
            payload = schema.load(request.get_json())
            cmd = masters_commands.UpsertPractice(
                **payload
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

    @fetch_masters_tenant(uow=message_bus.uow)
    def put(self, *args, **kwargs):
        cmd = masters_commands.UpdateAccount(
            **request.get_json()
        )
        message_bus.handle(cmd), 201


class AccountRead(Resource):

    def get(self):
        pass


class FunctionWrite(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    def post(self, *args, **kwargs):
        try:
            schema = master_validations.FunctionWriteSchema()
            payload = schema.load(request.get_json())
            processed_payload = masters_service.prepare_function_data_for_write(payload, kwargs['uow'])
            cmd = masters_commands.UpsertFunction(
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

    @fetch_masters_tenant(uow=message_bus.uow)
    def put(self, *args, **kwargs):
        cmd = masters_commands.UpdateFunction(
            **request.get_json()
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class OrganisationWrite(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    def post(self, *args, **kwargs):
        try:
            schema = master_validations.OrganisationWriteSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        cmd = masters_commands.CreateOrganisation(
            **payload
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201

    @fetch_masters_tenant(uow=message_bus.uow)
    def put(self, *args, **kwargs):
        cmd = masters_commands.UpdateOrganisation(
            **request.get_json()
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class SubsidiaryWrite(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    def post(self, *args, **kwargs):
        try:
            schema = master_validations.SubsidiaryWriteSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        cmd = masters_commands.CreateSubsidiary(
            **payload
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201

    @fetch_masters_tenant(uow=message_bus.uow)
    def put(self, *args, **kwargs):
        cmd = masters_commands.UpdateSubsidiary(
            **request.get_json()
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class SkillMasterWrite(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    def post(self, *args, **kwargs):
        try:
            schema = master_validations.SkillMasterWriteSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        cmd = masters_commands.CreateSkill(
            **payload
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201

    @fetch_masters_tenant(uow=message_bus.uow)
    def put(self, *args, **kwargs):
        cmd = masters_commands.UpdateSkill(
            **request.get_json()
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class TitleWrite(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    def post(self, *args, **kwargs):
        try:
            schema = master_validations.TitleWriteSchema()
            payload = schema.load(request.get_json())
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, 400
        cmd = masters_commands.CreateTitle(
            **payload
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201

    @fetch_masters_tenant(uow=message_bus.uow)
    def put(self, *args, **kwargs):
        cmd = masters_commands.UpdateTitle(
            **request.get_json()
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class AccountAutoSuggestionsRead(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    @login_required
    def get(self, *args, **kwargs):
        result = masters_service.get_account_auto_suggestions(kwargs['search_string'], kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'search string not found'}, 204
        return {'response': 'success', 'results': result}, 200


class GradeAutoSuggestionsRead(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    @login_required
    def get(self, *args, **kwargs):
        result = masters_service.get_grade_auto_suggestions(kwargs['search_string'], kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'search string not found'}, 204
        return {'response': 'success', 'results': result}, 200


class SubGradeAutoSuggestionsRead(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    @login_required
    def get(self, *args, **kwargs):
        result = masters_service.get_sub_grade_auto_suggestions(kwargs['search_string'], kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'search string not found'}, 204
        return {'response': 'success', 'results': result}, 200


class DepartmentAutoSuggestionsRead(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    @login_required
    def get(self, *args, **kwargs):
        result = masters_service.get_department_auto_suggestions(kwargs['search_string'], kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'search string not found'}, 204
        return {'response': 'success', 'results': result}, 200


class FunctionAutoSuggestionsRead(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    @login_required
    def get(self, *args, **kwargs):
        result = masters_service.get_function_auto_suggestions(kwargs['search_string'], kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'search string not found'}, 204
        return {'response': 'success', 'results': result}, 200


class LocationAutoSuggestionRead(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    @login_required
    def get(self, *args, **kwargs):
        headers = request.headers
        result = masters_service.get_location_auto_suggestions(kwargs['search_string'], kwargs['uow'], headers['Tenant-Id'])
        if not result:
            return {'response': 'failure', 'msg': 'search string not found'}, 204
        return {'response': 'success', 'results': result}, 200


class RoleAutoSuggestionRead(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    @login_required
    def get(self, *args, **kwargs):
        headers = request.headers
        result = masters_service.get_role_auto_suggestions(kwargs['search_string'], kwargs['uow'], headers['Tenant-Id'])
        if not result:
            return {'response': 'failure', 'msg': 'search string not found'}, 204
        return {'response': 'success', 'results': result}, 200


class ManagerAutoSuggestionRead(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    @login_required
    def get(self, *args, **kwargs):
        result = masters_service.get_manager_auto_suggestions(kwargs['search_string'], kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'search string not found'}, 204
        return {'response': 'success', 'results': result}, 200


class DownloadResume(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    @login_required
    def get(self, *args, **kwargs):
        result = masters_service.get_resume_url(kwargs['candidate_id'], kwargs['uow'], kwargs['minio'])
        if not result:
            return {'response': 'failure', 'msg': 'Unable to fetch resume'}, 204
        return result, 200


class AddMembersRead(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    @login_required
    def get(self, *args, **kwargs):
        result = masters_service.get_list_of_add_members(kwargs['search_string'], kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'add_members not found'}, 204
        return {'response': 'True', 'results': result}, 200


class JobFamilyWrite(Resource):
    @fetch_masters_tenant(uow=message_bus.uow)
    def post(self, *args, **kwargs):
        try:
            schema = master_validations.JobFamilyWriteSchema()
            payload = schema.load(request.get_json())
            cmd = masters_commands.CreateJobFamily(
                **payload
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



class JobFamilyAutoSuggestionRead(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    @login_required
    def get(self, *args, **kwargs):
        result = masters_service.get_job_family_auto_suggestions(kwargs['search_string'], kwargs['uow'])
        if not result:
            return {'response': 'failure', 'msg': 'search string not found'}, 204
        return {'response': 'success', 'results': result}, 200


class CareerStreamWrite(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    def post(self, *args, **kwargs):
        try:
            schema = master_validations.CareerStreamWriteSchema()
            payload = schema.load(request.get_json())
            cmd = masters_commands.CreateCareerStream(
                **payload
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


class CountryAutoSuggestion(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    @login_required
    def get(self, *args, **kwargs):
        result = masters_service.get_list_of_countries(kwargs['search_string'], kwargs['uow'])
        if not result:
            return {'response': False, 'msg': 'country not found'}, 202
        return {'response': True, 'results': result}, 200


class VisaMasterWrite(Resource):
    @fetch_masters_tenant(uow=message_bus.uow)
    def post(self, *args, **kwargs):
        try:
            schema = master_validations.VisaMasterWriteSchema()
            payload = schema.load(request.get_json())
            cmd = masters_commands.UpsertVisaMaster(
                **payload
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

    @fetch_masters_tenant(uow=message_bus.uow)
    def put(self, *args, **kwargs):
        cmd = masters_commands.UpdateVisaMaster(
            **request.get_json()
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class VisaAutoSuggestion(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    @login_required
    def get(self, *args, **kwargs):
        result = masters_service.get_list_of_visa(kwargs['search_string'], kwargs['uow'])
        if not result:
            return {'response': False, 'msg': 'Master Visa not found'}, 202
        return {'response': True, 'results': result}, 200


class CertificateMasterWrite(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    def post(self, *args, **kwargs):

        try:
            schema = master_validations.CertificateMasterWriteSchema()
            payload = schema.load(request.get_json())
            #if payload.get('skills', False) is False:
            #    payload['skills'] = []
            if payload.get('effective_date', False) is False:
                payload['effective_date'] = None
            if payload.get('validity', False) is False:
                payload['validity'] = None
            if payload.get('activate', False) is False:
                payload['activate'] = False
            #else:
            #    if payload['activate'] is None:
            #        payload['activate'] = True

            cmd = masters_commands.UpsertCertificateMaster(
                **payload
            )
            message_bus.handle(cmd)
            return {'response': 'success'}, 201
        except ValidationError as err:
            return get_response(None, err.messages, 4000, False),400
        except DatabaseError as ex:
            message = ex.args if ex.args else 'failure'
            return get_response(message, 'DatabaseError', 4000, False), 400
        except Exception as err:
            return get_response('failure', 'Something went wrong', 5000, False), \
                   500

    @fetch_masters_tenant(uow=message_bus.uow)
    def put(self, *args, **kwargs):
        payload = certificate_update_master.parse_args()
        if payload.validity is not None:
            if payload.validity < payload.effective_date:
                return {'response': 'failure', 'message': 'Validity should be greater than Effective Date'}, 202
        cmd = masters_commands.UpdateCertificateMaster(
            **payload
        )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201


class CertificateAutoSuggestion(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    @login_required
    def get(self, *args, **kwargs):
        result = masters_service.get_list_of_certificate(kwargs['search_string'], kwargs['uow'])
        if not result:
            return {'response': False, 'msg': 'Master Certificate not found'}, 202
        return {'response': True, 'results': result}, 200


class ProjectAutoSuggestion(Resource):

    @fetch_masters_tenant(uow=message_bus.uow)
    # @login_required
    def get(self, *args, **kwargs):
        result = masters_service.get_list_of_projects(kwargs['search_string'], kwargs['uow'])
        if not result:
            return {'response': False, 'msg': 'Master projects not found'}, 202
        return {'response': True, 'results': result}, 200


