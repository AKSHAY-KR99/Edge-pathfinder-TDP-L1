# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import math
import json
import rollbar
#from flask_api import status
from flask_restful import reqparse


class DSController:

    def __init__(self):
        from app import app
        self.requests = app.config['REQUESTS'].req
        self.headers = app.config['JSON_REQUEST_HEADERS']
        self.resume_parser_url = app.config['RESUME_PARSER']
        self.profile_skill_extraction_url = app.config['PROFILE_SKILL_EXTRACTION']
        self.profile_skill_prediction_url = app.config['PROFILE_SKILL_PREDICTION']
        self.suggestions_url = app.config['DS_SUGGESTIONS']
        self.specialization_recommendations_url = app.config['SPECIALIZATION_RECOMMENDATIONS']
        self.profile_specializations_url = app.config['PROFILE_SPECIALIZATIONS']
        self.skill_recommendations_url = app.config['SKILL_RECOMMENDATIONS']
        self.trending_url = app.config['SKILL_TRENDS']
        self.career_path_by_role_url = app.config['CAREER_PATH_BY_ROLE']
        self.career_path_prediction_url = app.config['CAREER_PATH_PREDICTIONS']
        self.role_to_skills_url = app.config['ROLE_TO_SKILL']
        self.role_specializations_url = app.config['ROLE_SPECIALIZATIONS']
        self.job_recommendations_url = app.config['JOB_RECOMMENDATIONS']
        self.near_skills_url = app.config['NEAR_SKILLS']
        self.role_to_title_url = app.config['ROLE_TO_TITLE']
        self.proficiency_mapping = {
            'foundation': 1,
            'intermediate': 2,
            'advanced': 3,
            'expert': 4
        }
        self.results_count = 20

    def resume_parser(self, resume: str, tenant_id: str) -> dict:

        # Call to Resume Parser behind DS Gateway
        try:

            headers = self.headers.copy()
            headers['TENANT-ID'] = tenant_id
            parser_response = self.requests.post(
                url=self.resume_parser_url,
                data=json.dumps({'content': resume, 'meta_data': True}),
                headers=headers
            )
            if parser_response.status_code == 200:
                return {'response': True, 'parsed_resume': parser_response.json()}
            else:
                return {'response': False, 'message': 'Parsing Failure'}
        except Exception as e:
            rollbar.report_exc_info()
            return {'response': False, 'message': 'Parsing Failure'}

    def profile_skill_extraction(self, extracted_resume_text: str, tenant_id: str) -> dict:

        # Call to Profile Skill Extraction Service behind DS Gateway
        try:
            headers = self.headers.copy()
            headers['TENANT-ID'] = tenant_id
            skill_extraction_response = self.requests.post(
                url=self.profile_skill_extraction_url,
                data=json.dumps({'resume_text': extracted_resume_text}),
                headers=headers
            )
            if skill_extraction_response.status_code == 200:
                return skill_extraction_response.json()
            else:
                return {'response': False, 'message': 'Profile Skill Extraction Failure'}
        except Exception as e:
            rollbar.report_exc_info()
            return {'response': False, 'message': 'Profile Skill Extraction Failure'}

    def profile_skill_categorization(self, resume_parser_output: dict, tenant_id: str) -> dict:
        try:
            headers = self.headers.copy()
            headers['TENANT-ID'] = tenant_id
            skill_prediction_response = self.requests.post(
                url=self.profile_skill_prediction_url,
                data=json.dumps(resume_parser_output),
                headers=headers
            )
            if skill_prediction_response.status_code == 200:
                skills = skill_prediction_response.json()
                predicted_skills = []
                if skills.get('skills', False) is not False:
                    for skill in skills['skills']:
                        temp = dict()
                        temp['skill_name'] = skill['skill']
                        temp['skill_type'] = 'primary' if skill['skill_type'] == 1 else 'secondary'
                        total_exp_in_months = skill['total_exp_in_each_skill']
                        extracting_years = math.floor(total_exp_in_months / 12)
                        if extracting_years != 0:
                            years_in_months = extracting_years * 12
                            extracted_months = abs(total_exp_in_months - years_in_months)
                        else:
                            extracted_months = total_exp_in_months
                        temp['experience_in_years'] = extracting_years
                        temp['experience_in_months'] = extracted_months
                        temp['latest_use'] = skill['lastest_use']
                        predicted_skills.append(temp)
                    return {
                        'response': True,
                        'predicted_skills': predicted_skills
                    }
                else:
                    return {
                        'response': False,
                        'message': 'Profile Skill Prediction Failure'
                    }
            else:
                return {
                    'response': False,
                    'message': 'Profile Skill Prediction Failure',
                    'total_response_time_from_ds_service': 0
                }
        except Exception as e:
            rollbar.report_exc_info()
            return {
                'response': False,
                'message': 'Profile Skill Prediction Failure',
                'total_response_time_from_ds_service': 0
            }

    def suggestions(self, term: str, dictionary: str) -> dict:
        try:
            if 'TENANT-ID' not in self.headers:
                self.headers.update({"TENANT-ID":reqparse.request.headers.get('TENANT-ID', 'pathfinder-default')})
            suggestion_response = self.requests.get(
                url=self.suggestions_url,
                headers=self.headers,
                params=(
                    ('term', term),
                    ('dictionary', dictionary)
                )
            )
            if suggestion_response.status_code == 200:
                suggestions = suggestion_response.json()
                if suggestions.get('suggestions', False) is not False and len(suggestions['suggestions']) > 0:
                    return {
                        'response': True,
                        'suggestions': suggestions['suggestions']
                    }
                else:
                    return {'response': False, 'message': 'No Suggestions Available'}
            else:
                return {'response': False, 'message': 'Unable to fetch suggestions'}
        except Exception as e:
            rollbar.report_exc_info()
            return {'response': False, 'message': 'Unable to fetch suggestions'}

    def fetch_specialization_recommendations_for_profile(self, profile_data: dict, tenant_id: str) -> dict:
        """
        It will fetch specialization recommendation for a profile.

        Parameters:
            tenant_id (str): Tenant Id
            profile_data (dict): This is a request object.
                Request_body: {
                'primary_skills': {'skill_name': str, 'skill_proficiency': str, 'last_used': str},
                'secondary_skills': {'skill_name': str, 'skill_proficiency': str, 'last_used': str},
                'project_skills': List,
                'titles': List[str],
                'role': str
            }
        Returns:
            response:{
                'response': bool,
                'recommendations': {
                    'Skill Specialisation': [{
                        'Mandatory Skills': [[skill_name, trending, skill_match ]],
                        'Additional Skills': [[skill_name, trending, skill_match ]],
                        'Specialisation Flag': bool,
                    }]
                }
            }
            response is true if we get response from DS service, else False.
        Example:
            {
                "response": True, "recommendations": {
                    'Skill Specialisation': [{
                        'Mandatory Skills': [['PySpark', True, True ]],
                        'Additional Skills': [['Python', False, True ], ['Sql', False, True ]],
                        'Specialisation Flag': True,
                    }]
                }
            }
        Raises:
            None
        """
        try:
            profile_data['topn'] = self.results_count
            profile_data['formatOutput'] = True
            headers = self.headers.copy()
            headers['TENANT-ID'] = tenant_id
            specialization_recomm_response = self.requests.post(
                url=self.specialization_recommendations_url,
                headers=headers,
                data=json.dumps(profile_data)
            )
            if specialization_recomm_response.status_code == 200:
                recommendations = specialization_recomm_response.json()
                return {'response': True, 'recommendations': recommendations}
            else:
                return {'response': False, 'message': 'Unable to fetch Specialization Recommendations'}
        except Exception as e:
            rollbar.report_exc_info()
            return {'response': False, 'message': 'Unable to fetch Specialization Recommendations'}

    def fetch_profile_specializations(self, profile_data: dict, tenant_id: str) -> dict:
        """
        It will fetch specialization recommendation for a profile.

        Parameters:
            tenant_id (str): Tenant Id
            profile_data (dict): This is a request object.
                Request_body: {
                'primary_skills': {'skill_name': str, 'skill_proficiency': str, 'last_used': str},
                'secondary_skills': {'skill_name': str, 'skill_proficiency': str, 'last_used': str},
                'project_skills': List,
                'titles': List[str],
                'role': str
            }
        Returns:
            response:{
                'response': bool,
                'recommendations': {
                    'Skill Specialisation': [{
                        'Mandatory Skills': [[skill_name, trending, skill_match ]],
                        'Additional Skills': [[skill_name, trending, skill_match ]],
                        'Specialisation Flag': bool,
                    }]
                }
            }
            response is true if we get response from DS service, else False.
        Example:
            {
                "response": True, "recommendations": {
                    'Skill Specialisation': [{
                        'Mandatory Skills': [['PySpark', True, True ]],
                        'Additional Skills': [['Python', False, True ], ['Sql', False, True ]],
                        'Specialisation Flag': True,
                    }]
                }
            }
        Raises:
            None
        """
        try:
            profile_data['topn'] = self.results_count
            profile_data['formatOutput'] = True
            headers = self.headers.copy()
            headers['TENANT-ID'] = tenant_id
            specialization_recomm_response = self.requests.post(
                url=self.profile_specializations_url,
                headers=headers,
                data=json.dumps(profile_data)
            )
            if specialization_recomm_response.status_code == 200:
                recommendations = specialization_recomm_response.json()
                return {'response': True, 'recommendations': recommendations}
            else:
                return {'response': False, 'message': 'Unable to fetch Specialization Recommendations'}
        except Exception as e:
            rollbar.report_exc_info()
            return {'response': False, 'message': 'Unable to fetch Specialization Recommendations'}

    def fetch_role_specializations(self, profile_data: dict, tenant_id: str) -> dict:
        """
        It will fetch specialization recommendation for a role.

        Parameters:
            tenant_id (str): Tenant Id
            profile_data (dict): This is a request object.
                Request_body: {
                'primary_skills': {'skill_name': str, 'skill_proficiency': str, 'last_used': str},
                'secondary_skills': {'skill_name': str, 'skill_proficiency': str, 'last_used': str},
                'project_skills': List,
                'titles': List[str],
                'role': str,
                'next_role': str
            }
        Returns:
            response:{
                'response': bool,
                'recommendations': {
                    'Skill Specialisation': [{
                        'Mandatory Skills': [[skill_name, trending, skill_match ]],
                        'Additional Skills': [[skill_name, trending, skill_match ]],
                        'Specialisation Flag': bool,
                    }]
                }
            }
            response is true if we get response from DS service, else False.
        Example:
            {
                "response": True, "recommendations": {
                    'Skill Specialisation': [{
                        'Mandatory Skills': [['PySpark', True, True ]],
                        'Additional Skills': [['Python', False, True ], ['Sql', False, True ]],
                        'Specialisation Flag': True,
                    }]
                }
            }
        Raises:
            None
        """

        try:
            profile_data['topn'] = self.results_count
            profile_data['formatOutput'] = True
            headers = self.headers.copy()
            headers['TENANT-ID'] = tenant_id
            specialization_recomm_response = self.requests.post(
                url=self.role_specializations_url,
                headers=headers,
                data=json.dumps(profile_data)
            )
            if specialization_recomm_response.status_code == 200:
                recommendations = specialization_recomm_response.json()
                return {'response': True, 'recommendations': recommendations}
            else:
                return {'response': False, 'message': 'Unable to fetch Specialization Recommendations'}
        except Exception as e:
            rollbar.report_exc_info()
            return {'response': False, 'message': 'Unable to fetch Specialization Recommendations'}

    def fetch_skill_recommendations(self, profile_data: dict, tenant_id: str) -> dict:
        try:
            profile_data['topn'] = self.results_count
            profile_data['formatOutput'] = True
            headers = self.headers.copy()
            headers['TENANT-ID'] = tenant_id
            skill_recomm_response = self.requests.post(
                url=self.skill_recommendations_url,
                headers=headers,
                data=json.dumps(profile_data)
            )
            if skill_recomm_response.status_code == 200:
                recommendations = skill_recomm_response.json()
                if recommendations.get('response', False) is not False and recommendations['response']:
                    return {'response': True, 'recommendations': recommendations['Skills']}
                return {'response': False, 'message': 'Unable to fetch Skill Recommendations'}
            else:
                return {'response': False, 'message': 'Unable to fetch Skill Recommendations'}
        except Exception as e:
            rollbar.report_exc_info()
            return {'response': False, 'message': 'Unable to fetch Skill Recommendations'}

    def fetch_skill_trend(self, skills: dict) -> dict:
        """
        It will fetch trend of skills

        Parameters:
            skills (dict): This is a request object. request_body: {'skills': skills}
        Returns:
            response:
                {'response': bool, 'trends': [{'skill_name': str,'trending': bool, 'trend': {}  }]},
                response is true if we get response from DS service, else False. trends contain trends of skills.
        Raises:
            None
        """
        try:
            if 'TENANT-ID' not in self.headers:
                self.headers.update({"TENANT-ID":reqparse.request.headers.get('TENANT-ID', 'pathfinder-default')})
            skill_trending_response = self.requests.post(
                url=self.trending_url,
                headers=self.headers,
                json=skills
            )
            if skill_trending_response.status_code == 200:
                skill_trends = skill_trending_response.json()
                trends = []
                if skill_trends.get('results', False) is not False:
                    for skill, values in skill_trends['results'].items():
                        if len(values) > 0:
                            temp = dict()
                            temp['skill_name'] = skill
                            temp['trend'] = values
                            temp['trending'] = True if values['is_trending'] == 'yes' else False
                            del temp['trend']['z_score']
                            del temp['trend']['is_trending']
                            trends.append(temp)
                    return {'response': True, 'trends': trends}
                else:
                    return {'response': False, 'message': 'Unable to fetch skill trends'}
            else:
                return {'response': False, 'message': 'Unable to fetch skill trends'}
        except Exception as e:
            print(e)
            rollbar.report_exc_info()
            return {'response': False, 'message': 'Unable to fetch skill trends'}

    def fetch_career_path_by_role(self, role: str, tenant_id: str) -> dict:
        """
        It will fetch career role progression.

        Parameters:
            role (str): Role for which career path is required
        Returns:
            response:
                {'response': bool, 'career_paths': List[str]},
                response is true if we get response from DS service, else False.
                career_paths contain roles.
        Example:
            {"response": True, "career_paths": [
                "Tester III - Software Testing", "Developer II - Software Engineering",
                "Associate II - Business Analysis", "Associate II - Product Engineering"
                ]
            }
        Raises:
            None
        """
        payload = {'current_role': role, 'input_skills': []}
        headers = self.headers.copy()
        headers['TENANT-ID'] = tenant_id
        try:
            career_path_response = self.requests.post(
                url=self.career_path_by_role_url,
                headers=headers,
                data=json.dumps(payload)
            )
            if career_path_response.status_code == 200:
                career_paths = career_path_response.json()
                if career_paths['response']:
                    return {'response': True, 'career_paths': career_paths['Role-Progression']}
                return {'response': False, 'message': 'Unable to fetch career paths'}
            else:
                return {'response': False, 'message': 'Unable to fetch career paths'}
        except Exception as e:
            rollbar.report_exc_info()
            return {'response': False, 'message': 'Unable to fetch career paths'}

    def fetch_career_predictions(self, current_role: str, aspired_role: str):
        """
        It will fetch career Path.

        Parameters:
            current_role (str): Current role of candidate.
            aspired_role (str): Role for which candidate is aspired.
        Returns:
            response:
                {'response': bool, 'career_paths': List[List[str]]},
                response is true if we get response from DS service, else False.
                career_paths contain roles.
        Example:
            {"response": True, "career_paths": [[
                "Tester III - Software Testing", "Developer II - Software Engineering",
                "Associate II - Business Analysis", "Associate II - Product Engineering"
                ]]
            }
        Raises:
            None
        """
        payload = {'current_role': current_role, 'aspired_role': aspired_role, 'input_skills': []}
        try:
            career_path_predictions = self.requests.post(
                url=self.career_path_prediction_url,
                headers=self.headers,
                data=json.dumps(payload)
            )
            if career_path_predictions.status_code == 200:
                career_paths = career_path_predictions.json()
                if career_paths['response']:
                    return {'response': True, 'career_paths': career_paths['Career Paths']}
                else:
                    return {'response': False, 'message': 'Unable to fetch career predictions'}
            else:
                return {'response': False, 'message': 'Unable to fetch career predictions'}
        except Exception as e:
            rollbar.report_exc_info()
            return {'response': False, 'message': 'Unable to fetch career predictions'}

    def fetch_role_to_skills_mapping(self, role_name: str, titles: list, tenant_id: str, skill_count: int=None):
        """
        It will fetch skills.

        Parameters:
            role_name (str): Career path roles.
            titles (str): Titles
        Returns:
            response:
                {'response': bool, 'skills': List[str]},
                response is true if we get response from DS service, else False.
                skills contain skill with respect to career path.
        Example:
            { "skills": [
                "java", "javascript", "html", "selenium", "android", "scrum", "junit", "functional testing",
                "css", "eclipse", "hibernate", "testng", "ajax", "jquery", "selenium rc", "sprint planning",
                "angular js", "unit testing", "git", "integration testing" ],
              "response": True
            }
        Raises:
            None
        """
        #NOTE: Take this file functions and check in pathfider_service.py
        #file and make self.results_count as 10 if it works. As of now, Putting
        #Skill count as 10 for carrer progression 
        results_count = skill_count if skill_count else self.results_count
        payload = {
            'titles': titles,
            'role': role_name,
            'topn': results_count
        }
        headers = self.headers.copy()
        headers['TENANT-ID'] = tenant_id
        try:
            role_to_skill_response = self.requests.post(
                url=self.role_to_skills_url,
                headers=headers,
                data=json.dumps(payload)
            )
            if role_to_skill_response.status_code == 200:
                skills = role_to_skill_response.json()
                return {'response': True, 'skills': skills['nearSkills']}
            else:
                return {'response': False, 'message': 'Unable to fetch role to skill mappings'}
        except Exception as e:
            rollbar.report_exc_info()
            return {'response': False, 'message': 'Unable to fetch role to skill mappings'}

    def fetch_inferred_skills(self, skills: list, tenant_id: str):
        payload = {
            'skills': skills,
            'topn': self.results_count,
            'formatOutput': True
        }
        try:
            headers = self.headers.copy()
            headers['TENANT-ID'] = tenant_id
            inferred_skills_response = self.requests.post(
                url=self.near_skills_url,
                headers=headers,
                data=json.dumps(payload)
            )
            if inferred_skills_response.status_code == 200:
                skills = inferred_skills_response.json()
                if skills.get('nearSkills', False) is not False:
                    near_skills = [skill[0] for skill in skills['nearSkills']]
                    return {'response': True, 'skills': near_skills}
            else:
                return {'response': False, 'message': 'Unable to fetch inferred skills'}
        except Exception as e:
            rollbar.report_exc_info()
            return {'response': False, 'message': 'Unable to fetch inferred skills'}

    def fetch_job_recommendations(self, candidate_id, job_ids):
        payload = {
            'candidate_id': candidate_id,
            'jobs_id': job_ids
        }
        try:
            tenant_id = self.headers['TENANT-ID']
            self.headers['TENANT-ID'] = tenant_id.replace('_', '-')
            print(self.headers,flush=True)
            job_recommendations = self.requests.post(
                url=self.job_recommendations_url,
                headers=self.headers,
                data=json.dumps(payload)
            )
            if job_recommendations.status_code == 200:
                recommendations = job_recommendations.json()
                return recommendations
            else:
                return {'response': False, 'message': 'Unable to fetch job recommendations'}
        except Exception as e:
            rollbar.report_exc_info()
            return {'response': False, 'message': 'Unable to fetch job recommendations'}

    def fetch_title_recommendations_based_on_role(self, role):
        payload = {
            'role': role,
            'formatOutput': True
        }
        try:
            recommendations = self.requests.post(
                url=self.role_to_title_url,
                headers=self.headers,
                data=json.dumps(payload)
            )
            if recommendations.status_code == 200:
                results = recommendations.json()
                if results.get('nearTitles', False) is not False:
                    results_list = []
                    for title in results['nearTitles']:
                        results_list.append(title[0])
                    return {'response': True, 'results': results_list}
                else:
                    return {'response': False, 'message': 'Unable to fetch titles for given role'}
            else:
                return {'response': False, 'message': 'Unable to fetch titles for given role'}
        except Exception as e:
            rollbar.report_exc_info()
            return {'response': False, 'message': 'Unable to fetch titles for given role'}
