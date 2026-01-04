# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form
#from flask_api import status

from bootstrap import ds_bootstrap
from flask_restful import Resource
from tenancy.tenancy_checker import fetch_ds_tenant
from service_layer.controllers.auth_controller import login_required

message_bus = ds_bootstrap.bootstrap()


class SkillSuggestions(Resource):

    @fetch_ds_tenant(ds_service=message_bus.ds_service)
    @login_required
    def get(self, *args, **kwargs):
        result = kwargs['ds_service'].get_suggestions(kwargs['search_string'], 'skill')
        if not result:
            return {'response': 'failure', 'msg': 'No Skill Suggestion Found'}, 204
        return {'response': 'success', 'results': result}, 200


class TitleSuggestions(Resource):

    @fetch_ds_tenant(ds_service=message_bus.ds_service)
    @login_required
    def get(self, *args, **kwargs):
        result = kwargs['ds_service'].get_suggestions(kwargs['search_string'], 'title')
        if not result:
            return {'response': 'failure', 'msg': 'No Title Suggestion Found'}, 204
        return {'response': 'success', 'results': result}, 200


class DomainSuggestions(Resource):

    @fetch_ds_tenant(ds_service=message_bus.ds_service)
    @login_required
    def get(self, *args, **kwargs):
        result = kwargs['ds_service'].get_suggestions(kwargs['search_string'], 'domain')
        if not result:
            return {'response': 'failure', 'msg': 'No Domain Suggestion Found'}, 204
        return {'response': 'success', 'results': result}, 200


class CompanySuggestions(Resource):

    @fetch_ds_tenant(ds_service=message_bus.ds_service)
    @login_required
    def get(self, *args, **kwargs):
        result = kwargs['ds_service'].get_suggestions(kwargs['search_string'], 'company')
        if not result:
            return {'response': 'failure', 'msg': 'No Company Suggestion Found'}, 204
        return {'response': 'success', 'results': result}, 200


class InstituteSuggestions(Resource):

    @fetch_ds_tenant(ds_service=message_bus.ds_service)
    @login_required
    def get(self, *args, **kwargs):
        result = kwargs['ds_service'].get_suggestions(kwargs['search_string'], 'institute')
        if not result:
            return {'response': 'failure', 'msg': 'No institute Suggestion Found'}, 204
        return {'response': 'success', 'results': result}, 200


class SkillTrends(Resource):

    @fetch_ds_tenant(ds_service=message_bus.ds_service)
    @login_required
    def get(self, *args, **kwargs):
        result = kwargs['ds_service'].get_skill_trends(kwargs['skill'])
        if not result:
            return {'response': 'failure', 'msg': 'No skill trends Found'}, 204
        return {'response': 'success', 'results': result}, 200


class RoleToTitleRecommendations(Resource):

    @fetch_ds_tenant(ds_service=message_bus.ds_service)
    @login_required
    def get(self, *args, **kwargs):
        result = kwargs['ds_service'].role_to_title_recommendations(kwargs['role'])
        if not result['response']:
            return {'response': 'failure', 'msg': result['message']}, 202
        return {'response': 'success', 'results': result}, 200
