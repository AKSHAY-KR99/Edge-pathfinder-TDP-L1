# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import pandas as pd
from typing import List
from service_layer.uow.sql_uow.pathfinder_sql_uow import PathfinderSQLUoW


class FiltersController(object):

    def __init__(self):
        pass

    def _get_role_id_by_job_family_id(self, job_family_list: List, uow: PathfinderSQLUoW):
        """
        It will fetch role_id from role table which is mapped to job_familiy_id.

        Parameters:
            job_family_list (list): candidate id.
            uow (PathfinderSQLUoW): Pathfinder sql uow.
        Returns:
            list of role_id.
        Raises:
            None
        """
        with uow:
            job_family_list = [i.replace("'", "") for i in job_family_list]
            _roles = list(uow.session.execute(
                """SELECT CAST(id as VARCHAR) FROM role WHERE job_family_id IN :job_family_list""",
                dict(job_family_list=tuple(job_family_list))
            ))
            role_ids = [role.id for role in _roles]
            return role_ids

    def prepare_standard_filters_list(self, standard_filters: list, uow: PathfinderSQLUoW):

        department_list = []
        title_list = []
        account_list = []
        grade_list = []
        start_date = None
        hiring_manager_list = []
        job_family_list = []
        experience_list = []
        job_id_list = []
        role_id_list = []

        for filter in standard_filters:
            # If object contains 'filter_id' and 'value' then we proceed further.
            if filter.get('filter_id', False) is not False and filter.get('value', False) is not False:
                if filter['filter_id'] == 'department':
                    department_list.append("'" + filter['value'] + "'")
                if filter['filter_id'] == 'job_title':
                    title_list.append("'" + str(filter['value']).lower() + "'")
                if filter['filter_id'] == 'account':
                    account_list.append("'" + filter['value'] + "'")
                if filter['filter_id'] == 'grade':
                    grade_list.append("'" + filter['value'] + "'")
                if filter['filter_id'] == 'job_after_date':
                    start_date = filter['value']
                if filter['filter_id'] == 'hiring_manager':
                    hiring_manager_list.append("'" + filter['value'] + "'")
                if filter['filter_id'] == 'job_family':
                    job_family_list.append("'" + filter['value'] + "'")
                if filter['filter_id'] == 'experience':
                    experience_list.append("'" + filter['value'] + "'")
                if filter['filter_id'] == 'job_id':
                    job_id_list.append("'" + filter['value'] + "'")

        # when job_family_list exists then get role_id from role table which is mapped to job_family_id.
        if len(job_family_list) > 0:
            role_id_list = self._get_role_id_by_job_family_id(job_family_list, uow)

        if len(department_list) == 0 and len(title_list) == 0 and len(account_list) == 0 and len(grade_list) == 0\
                and start_date is None and len(job_id_list) == 0:
            return {}
        return {
            'department_list': department_list,
            'title_list': title_list,
            'account_list': account_list,
            'grade_list': grade_list,
            'start_date': start_date,
            'hiring_manager_list': hiring_manager_list,
            'job_family_list':  job_family_list,
            'experience_list': experience_list,
            'job_id_list': job_id_list,
            'role_id_list': role_id_list
        }

    def prepare_smartjob_filters_list(self, candidate_id, smart_job_filters, uow: PathfinderSQLUoW):
        filter_dict = {}
        for filter in smart_job_filters:
            if filter['value'] == 'Y':
                try:
                    filters = eval('self.' + filter['filter_id'] + '(candidate_id, uow)')
                    if filters is not None:
                        filter_dict[filter['filter_id']] = filters
                except AttributeError:
                    pass
        return filter_dict



    def prepare_standard_filters_list_for_es(self, standard_filters: list, uow: PathfinderSQLUoW, group_sbu_check=False):

        department_list = []
        title_list = []
        account_list = []
        grade_list = []
        start_date = None
        hiring_manager_list = []
        job_family_list = []
        experience_dict = {}
        job_id_list = []
        role_id_list = []
        sub_grade_list = []
        group_sbu_list = []

        for filter in standard_filters:
            # If object contains 'filter_id' and 'value' then we proceed further.
            if filter.get('filter_id', False) is not False and filter.get('value', False) is not False:
                if filter['filter_id'] == 'department':
                    department_list.append( filter['value'] )
                if filter['filter_id'] == 'job_title':
                    title_list.append( str(filter['value']) )
                if filter['filter_id'] == 'account':
                    account_list.append(filter['value'] )
                if filter['filter_id'] == 'grade':
                    grade_list.append(filter['value'] )
                if filter['filter_id'] == 'job_after_date':
                    start_date = filter['value']
                if filter['filter_id'] == 'hiring_manager':
                    hiring_manager_list.append(filter['value'] )
                if filter['filter_id'] == 'job_family':
                    job_family_list.append( filter['value'] )
                if filter['filter_id'] == 'experience':
                    exp_range = filter['value'].split("-")
                    experience_dict["lower"] = int(exp_range[0])
                    experience_dict["upper"] = int(exp_range[1])
                if filter['filter_id'] == 'job_id':
                    job_id_list.append( filter['value'] )
                if filter['filter_id'] == 'sub_grade':
                    sub_grade_list.append( filter['value'] )
                if group_sbu_check:
                    if filter['filter_id'] == 'group_sbu':
                        group_sbu_list.append(filter['value'])


        # when job_family_list exists then get role_id from role table which is mapped to job_family_id.
        if len(job_family_list) > 0:
            role_id_list = self._get_role_id_by_job_family_id(job_family_list, uow)

        if len(department_list) == 0 and len(title_list) == 0 and len(account_list) == 0 and len(grade_list) == 0 \
                and start_date is None and len(hiring_manager_list) == 0 and len(job_family_list) == 0\
                and len(experience_dict) == 0 and len(job_id_list) == 0 and len(role_id_list) == 0 \
                and len(sub_grade_list) == 0 and len(group_sbu_list) == 0:
            return {}
        result_response = {
            'department_list': department_list,
            'title_list': title_list,
            'account_list': account_list,
            'grade_list': grade_list,
            'start_date': start_date,
            'hiring_manager_list': hiring_manager_list,
            'job_family_list':  job_family_list,
            'experience_dict': experience_dict,
            'job_id_list': job_id_list,
            'role_id_list': role_id_list,
            'sub_grade_list': sub_grade_list
        }

        if group_sbu_check:
            result_response["group_sbu_list"] = group_sbu_list
        return result_response

    def prepare_smartjob_filters_list_for_es(self, candidate_id, smart_job_filters, uow: PathfinderSQLUoW):
        filter_dict = {}
        for filter in smart_job_filters:
            if filter['value'] == 'Y':
                try:
                    filters = eval('self.' + filter['filter_id'] + "_for_es" + '(candidate_id, uow)')
                    #if filters is not None:
                    filter_dict[filter['filter_id']] = filters
                except AttributeError:
                    pass
            else:
                filter_dict[filter['filter_id']] = False
        return filter_dict

    def smart_job_skills_for_es(self, candidate_id, uow: PathfinderSQLUoW):
        with uow:
            skill_results = uow.session.execute(
                "SELECT TRIM(name) as name FROM skill WHERE candidate_id = :candidate_id",
                dict(candidate_id=candidate_id)
            )
            #print(skill_results)
            skill_results_df = pd.DataFrame(skill_results, columns=['name']) # or pd.DataFrame(skill_results.all(), columns=['name'])
            return list(skill_results_df['name'].values)

    def smart_job_skills(self, candidate_id, uow: PathfinderSQLUoW):
        return True


    def smart_job_eligible_for_es(self, candidate_id, uow: PathfinderSQLUoW):
        return True

    def fetch_preference(self, uow: PathfinderSQLUoW, column: tuple,  table_name: str, preference_id: str,
                       varchar: bool = True):
        if varchar:
            query = """SELECT CAST({} as VARCHAR) AS {} FROM {} 
                        WHERE preferences_id = :preference_id""".format(column[0], column[1], table_name)
        else:
            query = """SELECT {} AS {} FROM {}
                        WHERE preferences_id = :preference_id""".format(column[0], column[1], table_name)
        results = uow.session.execute(query, dict(preference_id=preference_id))
        results_df = pd.DataFrame(results, columns=[column[1]])
        return list(results_df[column[1]].values)

    def fetch_location_preference(self, uow: PathfinderSQLUoW, preference_id: str):
        results = uow.session.execute("""SELECT CONCAT_WS('|',trim(l.city), trim(l.state), trim(l.country)) full_location 
                                        FROM location_preferences lp
                                        JOIN location l ON l.id = lp.location_id AND lp.preferences_id = :preference_id
                                        """, dict(preference_id=preference_id))
        results_df = pd.DataFrame(results, columns=['full_location'])
        return list(results_df['full_location'].values)

    def smart_job_preferences_for_es(self, candidate_id, uow: PathfinderSQLUoW):
        with uow:
            preference_result = uow.session.execute(
                "SELECT CAST(id AS VARCHAR), candidate_id from preferences WHERE candidate_id = :candidate_id",
                dict(candidate_id=candidate_id)
            ).first()

            #accounts = functions = grades = locations =  managers = roles = skills = titles = list()

            if preference_result:
                preference = dict(preference_result)

                accounts = self.fetch_preference(uow, ('account_id','account_id'), 'account_preferences',
                                                 preference['id'])

                functions = self.fetch_preference(uow, ('function_id','function_id'), 'function_preferences',
                                                 preference['id'])

                grades = self.fetch_preference(uow, ('grade_id','grade_id'), 'grade_preferences', preference['id'])

                locations = self.fetch_location_preference(uow, preference['id'])

                managers = self.fetch_preference(uow, ('manager_id','manager_id'), 'manager_preferences',
                                                  preference['id'])

                skills = self.fetch_preference(uow, ('skill_name','skill_name'),  'skill_preferences', preference['id'],
                                               False)

                roles = self.fetch_preference(uow, ('role_id','role_id'), 'role_preferences', preference['id'])

                titles = self.fetch_preference(uow, ('title','title'), 'title_preferences', preference['id'], False)

            if not accounts and not functions and not grades and not locations and not managers and not roles and \
                    not skills and not titles:
                return {} # None
            return {
                'accounts': accounts,
                'functions': functions,
                'grades': grades,
                'locations': locations,
                'managers': managers,
                'roles': roles,
                'skills': skills,
                'titles': titles,
            }

    def smart_job_preferences(self, candidate_id, uow: PathfinderSQLUoW):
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
            if len(preferences_results) > 0:
                for pref in preferences_results:
                    preferences = dict(pref)
                accounts_results = list(uow.session.execute(
                    "SELECT CAST(account_id as VARCHAR) AS account_id FROM account_preferences"
                    " WHERE preferences_id = :preference_id",
                    dict(preference_id=preferences['id'])
                ))

                for acc in accounts_results:
                    accounts.append("'" + acc['account_id'] + "'")

                function_results = list(uow.session.execute(
                    "SELECT CAST(function_id as VARCHAR) AS function_id FROM function_preferences"
                    " WHERE preferences_id = :preference_id",
                    dict(preference_id=preferences['id'])
                ))

                for func in function_results:
                    functions.append("'" + func['function_id'] + "'")

                grades_list = list(uow.session.execute(
                    "SELECT CAST(grade_id as VARCHAR) AS grade_id FROM grade_preferences"
                    " WHERE preferences_id = :preference_id",
                    dict(preference_id=preferences['id'])
                ))

                for grade in grades_list:
                    grades.append("'" + grade['grade_id'] + "'")

                locations_results = list(uow.session.execute(
                    "SELECT CAST(location_id as VARCHAR) AS location_id FROM location_preferences"
                    " WHERE preferences_id = :preference_id",
                    dict(preference_id=preferences['id'])
                ))

                for location in locations_results:
                    locations.append("'" + location['location_id'] + "'")

                manager_results = list(uow.session.execute(
                    "SELECT CAST(manager_id as VARCHAR) AS manager_id FROM manager_preferences"
                    " WHERE preferences_id = :preference_id",
                    dict(preference_id=preferences['id'])
                ))

                for manager in manager_results:
                    managers.append("'" + manager['manager_id'] + "'")

                skill_results = list(uow.session.execute(
                    "SELECT skill_name FROM skill_preferences"
                    " WHERE preferences_id = :preference_id",
                    dict(preference_id=preferences['id'])
                ))

                for skill in skill_results:
                    skills.append("'" + skill['skill_name'] + "'")

                role_results = list(uow.session.execute(
                    "SELECT CAST(role_id as VARCHAR) AS role_id FROM role_preferences"
                    " WHERE preferences_id = :preference_id",
                    dict(preference_id=preferences['id'])
                ))

                for role in role_results:
                    roles.append("'" + role['role_id'] + "'")

                title_results = list(uow.session.execute(
                    "SELECT title FROM title_preferences WHERE preferences_id = :preference_id",
                    dict(preference_id=preferences['id'])
                ))

                for title in title_results:
                    titles.append("'" + str(title['title']).lower() + "'")

            if len(accounts) == 0 and len(functions) == 0 and len(grades) == 0 and len(locations) == 0\
                    and len(managers) == 0 and len(roles) == 0 and len(skills) == 0 and len(titles) == 0:
                return None
            return {
                'accounts': accounts,
                'functions': functions,
                'grades': grades,
                'locations': locations,
                'managers': managers,
                'roles': roles,
                'skills': skills,
                'titles': titles,
            }



    def prepare_filter_query(self, standard_filters: dict, smartjob_filters: dict, applied_jobs: list):
        if (standard_filters == {} and smartjob_filters == {}) or \
                (standard_filters == {} and smartjob_filters == {} and
                 (smartjob_filters.get('smart_job_skills', False) is not False
                  or smartjob_filters['smart_job_skills'] is True)):
            query = "SELECT jb.job_id, jb.title as job_title, jb.apply_by," \
                    " jb.posted_date, loc.city, loc.country, jb.hot_job, jb.primary_skills, jb.secondary_skills, jd.additional_skills" \
                    " CAST(jb.grade_id AS VARCHAR) AS grade_id, CAST(jb.role_id AS VARCHAR) AS role_id," \
                    " CAST(jb.location_id AS VARCHAR) AS location_id, CAST(jb.account_id AS VARCHAR) AS account_id," \
                    " acc.account_name, prj.name as project_name, jb.open_positions," \
                    " to_char(jb.start_date, 'YYYY-MM-DD') AS start_date, jb.experience_lower," \
                    " g.grade_code, jb.resource_manager_id FROM job jb" \
                    " INNER JOIN location loc ON jb.location_id=loc.id INNER JOIN account acc ON" \
                    " jb.account_id=acc.id INNER JOIN project_job prj ON jb.project_id=prj.id INNER JOIN grade g" \
                    " ON jb.grade_id=g.id"

            if len(applied_jobs) > 0:
                query += " WHERE jb.job_id not in ({applied_jobs})".format(applied_jobs=','.join(applied_jobs))

            return query

        if len(applied_jobs) > 0:
            query = "SELECT jb.job_id, jb.title as job_title, jb.apply_by," \
                    " jb.posted_date, loc.city, loc.country, jb.hot_job, jb.primary_skills, jb.secondary_skills, jb.additional_skills" \
                    " CAST(jb.grade_id AS VARCHAR) AS grade_id, CAST(jb.role_id AS VARCHAR) AS role_id," \
                    " CAST(jb.location_id AS VARCHAR) AS location_id, CAST(jb.account_id AS VARCHAR) AS account_id," \
                    " acc.account_name, prj.name as project_name, jb.open_positions," \
                    " to_char(jb.start_date, 'YYYY-MM-DD') AS start_date, jb.experience_lower," \
                    " g.grade_code, jb.resource_manager_id FROM job jb" \
                    " INNER JOIN location loc ON jb.location_id=loc.id INNER JOIN account acc ON" \
                    " jb.account_id=acc.id INNER JOIN project_job prj ON jb.project_id=prj.id INNER JOIN grade g" \
                    " ON jb.grade_id=g.id WHERE jb.job_id" \
                    " not in ({applied_jobs}) AND (".format(applied_jobs=','.join(applied_jobs))
        else:
            query = "SELECT jb.job_id, jb.title as job_title, jb.apply_by," \
                    " jb.posted_date, loc.city, loc.country, jb.hot_job, jb.primary_skills, jb.secondary_skills, jb.additional_skills" \
                    " CAST(jb.grade_id AS VARCHAR) AS grade_id, CAST(jb.role_id AS VARCHAR) AS role_id," \
                    " CAST(jb.location_id AS VARCHAR) AS location_id, CAST(jb.account_id AS VARCHAR) AS account_id," \
                    " acc.account_name, prj.name as project_name, jb.open_positions," \
                    " to_char(jb.start_date, 'YYYY-MM-DD') AS start_date, jb.experience_lower," \
                    " g.grade_code, jb.resource_manager_id FROM job jb" \
                    " INNER JOIN location loc ON jb.location_id=loc.id INNER JOIN account acc ON" \
                    " jb.account_id=acc.id INNER JOIN project_job prj ON jb.project_id=prj.id INNER JOIN grade g" \
                    " ON jb.grade_id=g.id WHERE"

        if len(standard_filters) > 0:

            if len(standard_filters['department_list']) > 0:
                query += " jb.department_id IN ({department_list}) AND".format(
                    department_list=','.join(standard_filters['department_list']))
            if len(standard_filters['title_list']) > 0:
                query += " lower(jb.title) IN ({title_list}) AND".format(
                    title_list=','.join(standard_filters['title_list']))
            if len(standard_filters['account_list']) > 0:
                query += " jb.account_id IN ({account_list}) AND".format(
                    account_list=','.join(standard_filters['account_list']))
            if len(standard_filters['grade_list']) > 0:
                query += " g.grade_code IN ({grade_list}) AND".format(grade_list=','.join(standard_filters['grade_list']))
            if standard_filters['start_date'] not in (None, ''):
                query += " jb.start_date > '{start_date}' AND".format(start_date=standard_filters['start_date'])
            if len(standard_filters['hiring_manager_list']) > 0:
                query += " jb.hiring_manager_id IN ({hiring_manager_list}) AND".format(
                    hiring_manager_list=','.join(standard_filters['hiring_manager_list']))
            if len(standard_filters['experience_list']) > 0:
                query += " jb.experience_upper IN ({experience_list}) AND".format(
                    experience_list=','.join(standard_filters['experience_list']))
            if len(standard_filters['job_id_list']) > 0:
                query += " jb.job_id IN ({job_id_list}) AND".format(
                    job_id_list=','.join(standard_filters['job_id_list']))
            if len(standard_filters['role_id_list']) > 0:
                query += " jb.role_id IN ({role_id_list}) AND".format(
                    role_id_list=','.join(standard_filters['role_id_list']))

        if smartjob_filters.get('smart_job_preferences', False) is not False:
            if len(smartjob_filters['smart_job_preferences']) > 0:
                if len(smartjob_filters['smart_job_preferences']['accounts']) > 0:
                    query += " jb.account_id IN ({accounts}) OR".format(
                        accounts=','.join(smartjob_filters['smart_job_preferences']['accounts']))
                if len(smartjob_filters['smart_job_preferences']['functions']) > 0:
                    query += " jb.function_id IN ({functions}) OR".format(
                        functions=','.join(smartjob_filters['smart_job_preferences']['functions']))
                if len(smartjob_filters['smart_job_preferences']['grades']) > 0:
                    query += " g.grade_code IN ({grades}) OR".format(grades=','.join(
                        smartjob_filters['smart_job_preferences']['grades'])
                    )
                if len(smartjob_filters['smart_job_preferences']['locations']) > 0:
                    query += " jb.location_id IN ({locations}) OR".format(
                        locations=','.join(smartjob_filters['smart_job_preferences']['locations']))
                if len(smartjob_filters['smart_job_preferences']['managers']) > 0:
                    query += " jb.resource_manager_id IN ({managers}) OR".format(
                        managers=','.join(smartjob_filters['smart_job_preferences']['managers']))
                if len(smartjob_filters['smart_job_preferences']['roles']) > 0:
                    query += " jb.role_id IN ({roles}) OR".format(
                        roles=','.join(smartjob_filters['smart_job_preferences']['roles']))
                if len(smartjob_filters['smart_job_preferences']['titles']) > 0:
                    query += " lower(jb.title) IN ({titles}) OR".format(
                        titles=','.join(smartjob_filters['smart_job_preferences']['titles']))

        if query[-2:] == 'OR':
            query = query[:-2]
            if len(applied_jobs) > 0:
                query += " AND jb.job_id not in ({applied_jobs}))".format(applied_jobs=','.join(applied_jobs))
        elif query[-3:] == 'AND':
            query = query[:-3]
            if len(applied_jobs) > 0:
                query += " AND jb.job_id not in ({applied_jobs}))".format(applied_jobs=','.join(applied_jobs))

        return query
