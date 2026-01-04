# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import jwt
#from flask_api import status

from .Courses import Courses
from requests.exceptions import ReadTimeout


class EdCast(Courses):

    def __init__(self, x_api_key, shared_secret, email):
        super().__init__()
        from app import app
        self.jwt_instance = jwt
        self.x_api_key = x_api_key
        self.shared_secret = shared_secret
        self.email = email
        self.jwt_token = None
        self.fetch_courses_limit = app.config['EDCAST_FETCH_LIMIT']
        self.requests = app.config['REQUESTS'].req
        self.ed_cast_auth_url = app.config['EDCAST_AUTH_URL']
        self.ed_cast_cards_url = app.config['EDCAST_CARDS_URL']

    def get_connection(self):
        auth_token = self.jwt_instance.encode(
            {'email': str(self.email)}, self.shared_secret, algorithm='HS256'
        )
        access_token = self.requests.get(self.ed_cast_auth_url, headers={
            'X-API-KEY': self.x_api_key,
            'X-AUTH-TOKEN': auth_token
        })
        if access_token.status_code == 200:
            jwt_access_token = access_token.json()
            self.jwt_token = jwt_access_token['jwt_token']
            return True
        else:
            return False

    def get_courses_by_skills(self, skill):
        try:
            headers = {
                'X-API-KEY': self.x_api_key,
                'X-ACCESS-TOKEN': self.jwt_token
            }
            params = {
                'email': self.email,
                'q': skill,
                'limit': self.fetch_courses_limit,
                'offset': 0
            }
            results = self.requests.get(self.ed_cast_cards_url, headers=headers, params=params)
            if results.status_code == 200:
                courses = results.json()
                courses_data = self.format_courses(courses)
                return {'response': True, 'results': courses_data}
            elif results.status_code == 401 or results.status_code == 400:
                self.get_connection()
                headers = {
                    'X-API-KEY': self.x_api_key,
                    'X-ACCESS-TOKEN': self.jwt_token
                }
                results = self.requests.get(self.ed_cast_cards_url, headers=headers, params=params)
                if results.status_code == 200:
                    courses = results.json()
                    courses_data = self.format_courses(courses)
                    return {'response': True, 'results': courses_data}
                else:
                    return {'response': False, 'message': 'Unable to fetch courses'}
            else:
                return {'response': False, 'message': 'Unable to fetch courses'}
        except ReadTimeout:
            return {'response': False, 'message': 'Unable to fetch courses'}

    def format_courses(self, courses):
        courses_list = []
        for course in courses['cards']:
            temp = dict()
            temp['course_id'] = course['id']
            temp['type'] = course['cardType']
            try:
                temp['course_name'] = course.get('resource', None).get('title', None)
            except AttributeError:
                continue
            try:
                temp['image_url'] = course.get('resource', None).get('imageUrl', None)
            except AttributeError:
                temp['image_url'] = None
            try:
                temp['resource_url'] = course.get('resource', None).get('url', None)
            except AttributeError:
                temp['resource_url'] = None
            temp['duration'] = course['duration']
            temp['provider'] = course['provider']
            courses_list.append(temp)
        return courses_list
