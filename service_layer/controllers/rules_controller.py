# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form
import json
from typing import Dict

import rollbar


class RulesController(object):

    def __init__(self):
        from app import app
        self.rules_engine_stod_url = app.config['RULES_ENGINE_STOD_URL']
        self.headers = app.config['JSON_REQUEST_HEADERS']
        self.requests = app.config['REQUESTS'].req
        self.rules_engine = app.config['RULES_ENGINE']
        self.candidate_status_url = self.rules_engine['candidate_status_url']
        self.job_notification_url = self.rules_engine['job_notification_url']
        self.express_interest_url = self.rules_engine['express_interest_url']
        self.application_status_url = self.rules_engine['application_status_url']
        # self.fetch_application_status_url = self.rules_engine['fetch_application_status_url']

    def get_filtered_jobs_list_for_recommendation(self, jobs_list_for_recommendations: list, candidate_id,
                                                  results_size, source_fields: list, tenant_id: str):
        payload = {
            'results_size': results_size,
            'jobs_list_for_recommendations': jobs_list_for_recommendations,
            'source_fields': source_fields,
            'query_params': {
                'candidate_id': candidate_id
            }
        }
        self.headers['TENANT-ID'] = tenant_id.replace('-', '_')
        try:
            response_jobs = self.requests.post(url=self.rules_engine_stod_url,
                                               data=json.dumps(payload),
                                               headers=self.headers)
            if response_jobs.status_code == 200:
                return response_jobs.json()['results']
            else:
                return {'response': False, 'message': 'Rules Application Failure'}
        except Exception as e:
            rollbar.report_exc_info()
            return {'response': False, 'message': 'Rules Application Failure'}

    def update_job_notification(self, payload: Dict, tenant_id: str):
        self.headers['TENANT-ID'] = tenant_id.replace('-', '_')
        try:
            response = self.requests.post(url=self.job_notification_url,
                                          data=json.dumps(payload),
                                          headers=self.headers)
            if response.status_code == 200:
                return {'status': True, 'message': response.json()["message"]}
            else:
                return {'status': False, 'message': response.json()["message"]}
        except Exception as ex:
            rollbar.report_exc_info()
            return {'status': False, 'message': str(ex)}

    def update_express_interest(self, payload: Dict, tenant_id: str):
        self.headers['TENANT-ID'] = tenant_id.replace('-', '_')
        try:
            response = self.requests.post(url=self.express_interest_url,
                                          data=json.dumps(payload),
                                          headers=self.headers)
            if response.status_code == 200:
                return {'status': True, 'message': response.json()["message"]}
            else:
                return {'status': False, 'message': response.json()["message"]}
        except Exception as ex:
            rollbar.report_exc_info()
            return {'status': False, 'message': ex}

    def update_app_status(self, payload: Dict, tenant_id: str):
        self.headers['TENANT-ID'] = tenant_id.replace('-', '_')
        try:
            response = self.requests.post(url=self.application_status_url,
                                          data=json.dumps(payload),
                                          headers=self.headers)
            if response.status_code == 201:
                return {'status': True, 'message': response.json()["message"]}
            else:
                return {'status': False, 'message': response.json()["message"]}
        except Exception as ex:
            rollbar.report_exc_info()
            return {'status': False, 'message': ex}

    def fetch_candidate_project_status(self, headers):
        bench_candidates = list()
        deployed_candidates = list()
        try:
            results = self.requests.get(url=self.candidate_status_url, headers=headers)
            if results.status_code == 200:
                candidates = results.json()['results']
                for candidate in candidates['results']:
                    mapped_dict = dict()
                    mapped_dict['candidates'] = candidate
                    if candidate.get('on_bench', True):
                        bench_candidates.append(candidate['candidate_id'])
                    else:
                        deployed_candidates.append(candidate['candidate_id'])
                response_dict = {"bench": bench_candidates, "deployed": deployed_candidates}
                return response_dict
            else:
                return {'response': False, 'message': 'Unable to fetch Candidates'}
        except Exception:
            return {'response': False, 'message': 'Unable to fetch candidates'}

    def fetch_app_status(self, payload: Dict, tenant_id: str):
        self.headers['TENANT-ID'] = tenant_id.replace('-', '_')
        try:
            response = self.requests.post(url=self.fetch_application_status_url,
                                          data=json.dumps(payload),
                                          headers=self.headers)
            if response.status_code == 201:
                return {'status': True, 'message': response.json()["message"]}
            else:
                return {'status': False, 'message': response.json()["message"]}
        except Exception as ex:
            rollbar.report_exc_info()
            return {'status': False, 'message': ex}
