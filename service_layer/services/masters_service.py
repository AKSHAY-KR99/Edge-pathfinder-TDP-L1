# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import mimetypes
import unicodedata
from app import app
from sumy.utils import get_stop_words
from sumy.nlp.stemmers import Stemmer
from sumy.nlp.tokenizers import Tokenizer
from sumy.parsers.plaintext import PlaintextParser
from sumy.summarizers.lsa import LsaSummarizer as Summarizer
from service_layer.uow.sql_uow.masters_sql_uow import MastersSQLUoW
from service_layer.controllers.tenant_access_controller import TenantAccessController

def get_role_by_role_id(role_id: str, uow: MastersSQLUoW, name: str = ""):
    with uow:
        identifier = 'role_id'
        results = uow.session.execute(
            "SELECT CAST(id AS VARCHAR) AS id, role_name, role_description from role WHERE {} = :role_id".format(
                identifier),
            dict(role_id=role_id)
        ).first()
        uow.session.close()
        if results is None:
            return {'response': False, 'message': 'No Role Found'}
        description = "<ul>"
        stemmer = Stemmer('english')
        summarizer = Summarizer(stemmer)
        summarizer.stop_words = get_stop_words('english')
        try:
            parser = PlaintextParser.from_string(results.role_description, tokenizer=Tokenizer('english'))
            summary = []
            for sentence in summarizer(parser.document, 15):
                summary.append("<li>" + str(sentence) + "</li>")
            summary = "<br/>".join(summary)
            nfc_form = unicodedata.normalize('NFC', summary)
            summary = nfc_form.encode('ASCII', 'ignore').decode('ASCII')
            description = description + summary + "</ul>"
        except:
            description = results.role_description
        return {
            'response': True,
            'id': results.id,
            'role_name': results.role_name,
            'role_description': description
        }


def get_location_by_location_id(location_id: str, uow: MastersSQLUoW):
    with uow:
        results = list(uow.session.execute(
            """SELECT CAST(id AS VARCHAR) AS id, city, country, state, post_code, time_zone FROM location
            WHERE id = :location_id""", dict(location_id=location_id)
        ))
        return [dict(r) for r in results]


def get_grade_by_grade_id(grade_id: str, uow: MastersSQLUoW):
    with uow:
        results = list(uow.session.execute(
            """SELECT CAST(g.id AS VARCHAR) AS id, g.grade_code AS grade_code, g.grade_description AS grade_decription,
             g.level AS grade_level, sg.sub_grade_code AS sub_grade_code, 
             sg.sub_grade_description AS sub_grade_description, sg.level AS sub_grade_level 
             FROM grade g INNER JOIN sub_grade sg ON g.id = sg.grade_id WHERE grade_id = :grade_id""",
            dict(grade_id=grade_id)
        ))
        return [dict(r) for r in results]


def get_sub_grade_by_id(sub_grade_id: str, uow: MastersSQLUoW):
    with uow:
        results = list(uow.session.execute(
            """SELECT CAST(id AS VARCHAR) AS id, sub_grade_code, sub_grade_description, level 
            FROM sub_grade WHERE sub_grade.id = :sub_grade_id""", dict(sub_grade_id=sub_grade_id)
        ))
        return [dict(r) for r in results]


def get_account_auto_suggestions(search_string: str, uow: MastersSQLUoW):
    with uow:
        pattern = "'%s'" % ('%' + search_string + '%')
        results = list(uow.session.execute(
            """SELECT CAST(id AS VARCHAR) AS id, account_id, account_name AS name 
            FROM account WHERE account_name ILIKE {pattern}""".format(pattern=pattern)
        ))
        temp = [dict(r) for r in results]
        if len(temp) > 0:
            return temp
        return False


def get_grade_auto_suggestions(search_string: str, uow: MastersSQLUoW):
    with uow:
        pattern = "'%s'" % ('%' + search_string + '%')
        results = list(uow.session.execute(
            """SELECT CAST(id as VARCHAR) AS id, grade_description AS name FROM grade WHERE grade_code 
            ILIKE {pattern} or grade_description ILIKE {pattern}""".format(pattern=pattern)
        ))
        temp = [dict(r) for r in results]
        if len(temp) > 0:
            return temp
        return False


def get_sub_grade_auto_suggestions(search_string: str, uow: MastersSQLUoW):
    with uow:
        pattern = "'%s'" % ('%' + search_string + '%')
        results = list(uow.session.execute(
            """SELECT CAST(id as VARCHAR) AS id, sub_grade_description AS name FROM sub_grade WHERE 
            sub_grade_code ILIKE {pattern} or sub_grade_description ILIKE {pattern}""".format(pattern=pattern)
        ))
        temp = [dict(r) for r in results]
        if len(temp) > 0:
            return temp
        return False


def get_department_auto_suggestions(search_string: str, uow: MastersSQLUoW):
    with uow:
        pattern = "'%s'" % ('%' + search_string + '%')
        results = list(uow.session.execute(
            """SELECT CAST(id AS VARCHAR) AS id, name FROM department 
            WHERE name ILIKE {pattern}""".format(pattern=pattern)
        ))
        temp = [dict(r) for r in results]
        if len(temp) > 0:
            return temp
        return False


def get_function_auto_suggestions(search_string: str, uow: MastersSQLUoW):
    with uow:
        pattern = "'%s'" % ('%' + search_string + '%')
        results = list(uow.session.execute(
            """SELECT CAST(id AS VARCHAR) AS id, function_name AS name FROM function 
            WHERE function_name ILIKE {pattern}""".format(pattern=pattern)
        ))
        temp = [dict(r) for r in results]
        if len(temp) > 0:
            return temp
        return False


def get_location_auto_suggestions(search_string: str, uow: MastersSQLUoW, tenant_id: str):
    with uow:
        pattern = "'%s'" % (search_string + '%')
        tenants = app.config['ETC'].get('tenants_require_soft_delete', []) if app.config['APP_MODE'] != 'dev' \
            else eval(app.config['ETC'].get('tenants_require_soft_delete', []))
        if tenant_id in tenants:
            results = list(uow.session.execute(
                """SELECT distinct on (city) CAST(id AS VARCHAR) AS id, city || '|' || state || '|' || country  AS name FROM location
                WHERE is_active is not false and city ILIKE {pattern} OR country ILIKE {pattern} OR state ILIKE {pattern}""".format(pattern=pattern)
            ))
        else:
            results = list(uow.session.execute(
                """SELECT distinct on (city) CAST(id AS VARCHAR) AS id, city || '|' || state || '|' || country  AS name FROM location
                WHERE city ILIKE {pattern} OR country ILIKE {pattern} OR state ILIKE {pattern}""".format(
                    pattern=pattern)
            ))
        temp = [dict(r) for r in results]
        if temp:
            return temp
        return False


def get_role_auto_suggestions(search_string: str, uow: MastersSQLUoW, tenant_id: str):
    with uow:
        pattern = "'%s'" % ('%' + search_string + '%')
        sug_filter = TenantAccessController(tenant_id).get_suggestion_filters('role')
        tenants = app.config['ETC'].get('tenants_require_soft_delete', []) if app.config['APP_MODE'] != 'dev' \
            else eval(app.config['ETC'].get('tenants_require_soft_delete', []))
        query = ''
        if sug_filter:
            query = ' '.join([str(k)+"='"+str(v)+"'" if k!='operation' and isinstance(v, str) else str(k)+"="+str(v) if k!='operation'\
                and isinstance(v,int) else str(v) for k, v in sug_filter.items()])
        if tenant_id in tenants:
            results = list(uow.session.execute(
                """SELECT CAST(id AS VARCHAR) AS id, role_name AS name FROM role
                WHERE is_active is not false and role_name ILIKE {pattern} {query}""".format(pattern=pattern, query=query)
            ))
        else:
            results = list(uow.session.execute(
                """SELECT CAST(id AS VARCHAR) AS id, role_name AS name FROM role
                WHERE role_name ILIKE {pattern} {query}""".format(pattern=pattern,query=query)
            ))
        temp = [dict(r) for r in results]
        if len(temp) > 0:
            return temp
        return False


def get_manager_auto_suggestions(search_string: str, uow: MastersSQLUoW):
    with uow:
        pattern = "'%s'" % ('%' + search_string + '%')
        results = list(uow.session.execute(
            """SELECT candidate_id, first_name, last_name FROM candidate WHERE
             first_name ILIKE {pattern} OR last_name ILIKE {pattern}""".format(pattern=pattern)
        ))
        managers_list = []
        for r in results:
            temp = dict()
            temp['id'] = r.candidate_id
            temp['name'] = r.first_name + ' ' + r.last_name
            managers_list.append(temp)
        if len(managers_list) > 0:
            return managers_list
        return False


def get_job_family_auto_suggestions(search_string: str, uow: MastersSQLUoW):
    with uow:
        pattern = "'%s'" % ('%' + search_string + '%')
        results = list(uow.session.execute(
            """SELECT CAST(id AS VARCHAR) AS id, job_family_name, job_family_id 
            FROM job_family WHERE job_family_name ILIKE {pattern}""".format(pattern=pattern)
        ))
        job_family_list = []
        for r in results:
            job_family_list.append({
                'id': r.id,
                'job_family_id': r.job_family_id,
                'name': r.job_family_name
            })
        if len(job_family_list) > 0:
            return job_family_list
        return False


def get_resume_url(candidate_id: str, uow: MastersSQLUoW, minio_obj):
    with uow:
        candidate_fetch = uow.session.execute(
            """SELECT CAST(id AS VARCHAR) as id, resume_ext,resume_uploaded_name FROM candidate WHERE
            candidate_id = :candidate_id""", dict(candidate_id=candidate_id)
        ).first()
        if candidate_fetch is not None:
            if candidate_fetch.resume_ext is not None:
                key = str(candidate_fetch.resume_uploaded_name.split(".")[0]+'_'+str(candidate_fetch.id)).replace('-', '') + '.' + candidate_fetch.resume_ext
                file_url_object = minio_obj.fetch(None, key, generate_url=True, minutes=5)
                if file_url_object['success']:
                    if file_url_object['data'] is not None or file_url_object['data'] != '':
                        mime_type = mimetypes.guess_type(key)[0]
                        file_ext = mimetypes.guess_extension(mime_type)
                        resume_uploaded_name = candidate_fetch.resume_uploaded_name
                    return {
                        'response': True,
                        'url': file_url_object['data'],
                        'mime_type': mime_type,
                        'file_extension': file_ext,
                        'resume_uploaded_name': resume_uploaded_name
                    }
                else:
                    return {'response': False, 'message': 'Unable to generate URL'}
            else:
                return {'response': False, 'message': 'Unable to generate URL'}
        else:
            return {'response': False, 'message': 'Unable to find the candidate Id'}


def get_list_of_add_members(search_string: str, uow: MastersSQLUoW):
    with uow:
        pattern = "'%s'" % ('%' + search_string + '%')
        query = """
            SELECT 
                c.candidate_id, c.first_name, c.last_name, c.title,
                r.role_name, CAST(c.location_id AS VARCHAR) as location_id 
            FROM candidate c INNER JOIN role r 
            ON CAST(c.role_id AS UUID) = r.id 
            WHERE first_name ILIKE {pattern} OR last_name ILIKE {pattern} OR title ILIKE {pattern}
            UNION
            SELECT 
                c.candidate_id, c.first_name, c.last_name, c.title,
                r.role_name, CAST(c.location_id AS VARCHAR) as location_id 
            FROM candidate c INNER JOIN role r 
            ON CAST(c.role_id AS UUID) = r.id 
            WHERE CAST(c.role_id AS UUID) in (select id from role where role_name ILIKE {pattern})
            ORDER BY first_name, last_name, role_name;
        """
        results = list(uow.session.execute(query.format(pattern=pattern)))
        add_members_list = []
        for r in results:
            members_data = dict(r)
            location_details = uow.session.execute(
                "SELECT city, state FROM location where id = :id",
                dict(id=members_data['location_id'])
            ).first()
            members_data['city'] = location_details.city
            members_data['state'] = location_details.state
            uow.session.close()
            del members_data['location_id']
            add_members_list.append(members_data)
        if len(add_members_list) > 0:
            return add_members_list
        return False


def prepare_location_data_for_write(payload: dict):
    """
    prepare payload to write for location master
    """
    return_payload = payload
    return_payload['is_active'] = payload.get('is_active', None)
    return return_payload


def prepare_role_data_for_write(payload: dict, uow: MastersSQLUoW):
    with uow:
        return_payload = dict()
        return_payload['role_id'] = payload['role_id']
        return_payload['role_name'] = payload['role_name']
        return_payload['role_description'] = payload['role_description']
        return_payload['grade_id'] = None
        return_payload['job_family_id'] = None
        return_payload['career_stream_id'] = None
        return_payload['sub_job_family_id'] = None
        return_payload['sub_grade_id'] = None
        return_payload['job_titles'] = payload['job_titles']
        return_payload['role_type'] = payload.get('role_type', None)
        return_payload['is_active'] = payload.get('is_active', None)
        if payload['grade_id'] is not None and payload['grade_id'] != '':
            grade_result = uow.session.execute(
                "SELECT CAST(id AS VARCHAR ) AS grade_id FROM grade WHERE grade_code = :grade_code",
                dict(grade_code=payload['grade_id'])
            ).first()
            if grade_result is not None:
                return_payload['grade_id'] = grade_result.grade_id

        if payload['job_family_id'] is not None and payload['job_family_id'] != '':
            job_family_result = uow.session.execute(
                "SELECT CAST(id AS VARCHAR) AS job_family_id FROM job_family WHERE job_family_id = :job_family_id",
                dict(job_family_id=payload['job_family_id'])
            ).first()
            if job_family_result is not None:
                return_payload['job_family_id'] = job_family_result.job_family_id

        if payload['career_stream_id'] is not None and payload['career_stream_id'] != '':
            career_stream_result = uow.session.execute(
                "SELECT CAST(id AS VARCHAR) AS career_stream_id FROM career_stream WHERE"
                " career_stream_id = :career_stream_id",
                dict(career_stream_id=payload['career_stream_id'])
            ).first()
            if career_stream_result is not None:
                return_payload['career_stream_id'] = career_stream_result.career_stream_id

        if payload['sub_job_family_id'] is not None and payload['sub_job_family_id'] != '':
            sub_job_family_result = uow.session.execute(
                "SELECT CAST(id AS VARCHAR) AS sub_job_family_id FROM sub_job_family WHERE"
                " sub_job_family_id = :sub_job_family_id",
                dict(sub_job_family_id=payload['sub_job_family_id'])
            ).first()
            if sub_job_family_result is not None:
                return_payload['sub_job_family_id'] = sub_job_family_result.sub_job_family_id

        if payload['sub_grade_id'] is not None and payload['sub_grade_id'] != '':
            sub_grade_result = uow.session.execute(
                "SELECT CAST(id AS VARCHAR) AS sub_grade_id FROM sub_grade WHERE sub_grade_code = :sub_grade_id",
                dict(sub_grade_id=payload['sub_grade_id'])
            ).first()
            if sub_grade_result is not None:
                return_payload['sub_grade_id'] = sub_grade_result.sub_grade_id

        return return_payload


def prepare_function_data_for_write(payload: dict, uow: MastersSQLUoW):
    with uow:
        return_payload = dict()
        return_payload['short_name'] = payload['short_name']
        return_payload['function_name'] = payload['function_name']
        return_payload['function_status'] = payload['function_status']

        if payload.get('description', False) is False:
            return_payload['description'] = None
        else:
            return_payload['description'] = payload['description']

        if payload.get('primary_parent', False) is False:
            return_payload['primary_parent'] = None
        else:
            return_payload['primary_parent'] = payload['primary_parent']

        if payload.get('secondary_parents', False) is False:
            return_payload['secondary_parents'] = None
        else:
            return_payload['secondary_parents'] = payload['secondary_parents']

        if payload.get('primary_location', False) is False:
            return_payload['primary_location'] = None
        else:
            return_payload['primary_location'] = payload['primary_location']

        if payload.get('other_locations', False) is False:
            return_payload['other_locations'] = None
        else:
            return_payload['other_locations'] = payload['other_locations']

        if payload.get('cost_center', False) is False:
            return_payload['cost_center'] = None
        else:
            return_payload['cost_center'] = payload['cost_center']

        return return_payload


def get_list_of_countries(search_string: str, uow: MastersSQLUoW):
    with uow:
        pattern = "'%s'" % ('%' + search_string + '%')
        results = list(uow.session.execute(
            """SELECT DISTINCT(country) country FROM location WHERE country ILIKE {pattern}""".format(pattern=pattern)
        ))
        temp = [dict(r) for r in results]
        if len(temp) > 0:
            return temp
        return False


def get_list_of_certificate(search_string: str, uow: MastersSQLUoW):
    with uow:
        pattern = "'%s'" % ('%' + search_string + '%')
        results = list(uow.session.execute(
            """SELECT CAST(id AS VARCHAR) AS id, certificate_id, certificate_name AS name,
            issued_by, certification_url, skills FROM certificate_master
            WHERE certificate_name ILIKE {pattern} and activate is True""".format(pattern=pattern)
        ))
        temp = []
        for r in results:
            row = dict(r)
            row['skills'] = list(filter(None, row['skills']))
            temp.append(row)

        if len(temp) > 0:
            return temp
        return False


def get_list_of_visa(search_string: str, uow: MastersSQLUoW):
    with uow:
        pattern = "'%s'" % ('%' + search_string + '%')
        results = list(uow.session.execute(
            """SELECT CAST(id AS VARCHAR) AS id, visa_type AS name, visa_country FROM visa_master
            WHERE visa_type ILIKE {pattern} OR visa_country ILIKE {pattern}""".format(pattern=pattern)
        ))
        temp = [dict(r) for r in results]
        if len(temp) > 0:
            return temp
        return False


def get_list_of_projects(search_string: str, uow: MastersSQLUoW):
    with uow:
        pattern = "'%s'" % ('%' + search_string + '%')
        results = list(uow.session.execute(
            """SELECT CAST(pj.id AS VARCHAR) AS id, pj.project_id, pj.name,
            acc.account_id, acc.account_name from project_job pj LEFT JOIN
            account acc ON pj.account_id=acc.id
            WHERE name ILIKE {pattern}""".format(pattern=pattern)
        ))
        temp = [dict(r) for r in results]
        if len(temp) > 0:
            return temp
        return False
