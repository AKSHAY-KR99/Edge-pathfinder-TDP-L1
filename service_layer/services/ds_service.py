# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from service_layer.controllers.ds_controller import DSController


def get_suggestions(search_string: str, suggestion_type: str, ds_service: DSController):
    fetch_suggestions = ds_service.suggestions(search_string, suggestion_type)
    if fetch_suggestions['response']:
        return fetch_suggestions['suggestions']
    else:
        return False


def get_skill_trends(skill: str, ds_service: DSController):
    payload = {'skills': [skill]}
    skill_trends_response = ds_service.fetch_skill_trend(payload)
    del skill_trends_response['response']
    return skill_trends_response
