# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from service_layer.services.base_data_science_services import BaseDataScienceServices


class DataScienceService(BaseDataScienceServices):

    def __init__(self):
        super().__init__()

    def _role_to_title_recommendations(self, role: str):
        response = self.ds.fetch_title_recommendations_based_on_role(role)
        return response

    def _get_suggestion(self, search_string: str, suggestion_type: str):
        response = self.ds.suggestions(search_string, suggestion_type)
        if response['response']:
            return response['suggestions']
        else:
            return False

    def _get_skill_trends(self, skill: str):
        payload = {'skills': [skill]}
        response = self.ds.fetch_skill_trend(payload)
        del response['response']
        return response
