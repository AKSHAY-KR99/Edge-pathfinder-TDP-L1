from datetime import datetime

from service_layer.uow.sql_uow.pathfinder_sql_uow import PathfinderSQLUoW


class ProfileAnalysisController:

    def __init__(self):
        from app import app
        self.requests = app.config['REQUESTS'].req

    def get_profile_completion_by_candidate_id(self, candidate_id: str, uow: PathfinderSQLUoW):
        with uow:
            # Employee Profile Computation
            profile_results = uow.session.execute(
                "SELECT candidate_id, picture_url, resume_url, update_time FROM candidate WHERE"
                " candidate_id = :candidate_id",
                dict(candidate_id=candidate_id)
            ).first()

            # Employee Skills Computation
            primary_skills = 0
            secondary_skills = 0
            additional_skills = 0
            profile_skill_results = list(uow.session.execute(
                "SELECT skill_type, count(skill_type) as skill_count FROM skill "
                "WHERE candidate_id = :candidate_id GROUP BY skill_type", dict(candidate_id=candidate_id)
            ))

            if len(profile_skill_results) > 0:
                for skill in profile_skill_results:
                    if skill.skill_type == 'primary':
                        primary_skills = skill.skill_count
                    elif skill.skill_type == 'secondary':
                        secondary_skills = skill.skill_count
                    elif skill.skill_type == 'additional':
                        additional_skills = skill.skill_count

            # Preferences Computation
            preference_id = uow.session.execute(
                "SELECT CAST(id AS VARCHAR) AS id FROM preferences WHERE candidate_id = :candidate_id",
                dict(candidate_id=candidate_id)
            ).first()

            tables = [
                'account_preferences',
                'function_preferences',
                'grade_preferences',
                'location_preferences',
                'manager_preferences',
                'skill_preferences',
                'role_preferences',
                'title_preferences'
            ]

            """ Below mentioned code will generate query as described here.
            SELECT SUM(total_row) total from (
            SELECT CASE WHEN count(*)>0 THEN 1 ELSE 0 END total_row  FROM account_preferences WHERE preferences_id = {}
                UNION all
            SELECT CASE WHEN count(*)>0 THEN 1 ELSE 0 END total_row  FROM function_preferences WHERE preferences_id = {}
            ) as a
            """
            preferences_count = 0
            if preference_id is not None:
                _query = "SELECT SUM(total_row) total from ( "
                for index, preference in enumerate(tables):
                    if index > 0:
                        _query += " UNION ALL "
                    _query += "SELECT CASE WHEN count(*)>0 THEN 1 ELSE 0 END total_row FROM {preference} WHERE preferences_id = '{preference_id}'" \
                        .format(preference=preference, preference_id=preference_id.id)
                _query += " ) as a"
                if len(tables) > 0:
                    _preference_result = uow.session.execute(_query).first()
                    preferences_count = _preference_result.total

            # Project Computation
            project_results = list(uow.session.execute(
                "SELECT project_id, array_length(skills, 1) as skill_count FROM project_candidate WHERE"
                " candidate_id = :candidate_id",
                dict(candidate_id=candidate_id)
            ))

            project_count = 0
            project_having_skills_count = 0
            if len(project_results) > 0:
                for project in project_results:
                    project_count += 1
                    if project['skill_count'] is not None and project['skill_count'] > 0:
                        project_having_skills_count += 1

            # Certification Computation
            certification_results = list(uow.session.execute(
                "SELECT certificate_id, array_length(skills, 1) as skill_count FROM certificate WHERE"
                " candidate_id = :candidate_id",
                dict(candidate_id=candidate_id)
            ))

            certificate_count = 0
            certificates_having_skills_count = 0
            if len(certification_results) > 0:
                for certificate in certification_results:
                    certificate_count += 1
                    if certificate['skill_count'] is not None and certificate['skill_count'] > 0:
                        certificates_having_skills_count += 1

            # Visa Details Check
            visa_result = uow.session.execute(
                "SELECT COUNT(*) as visa_count FROM visa_details WHERE candidate_id = :candidate_id",
                dict(candidate_id=candidate_id)
            ).first()

            # Work Experience Check
            work_experience_result = uow.session.execute(
                "SELECT COUNT(*) as work_exp_count FROM work_experience WHERE candidate_id = :candidate_id",
                dict(candidate_id=candidate_id)
            ).first()

            # Education Check
            education_result = uow.session.execute(
                "SELECT COUNT(*) as edu_count FROM education WHERE candidate_id = :candidate_id",
                dict(candidate_id=candidate_id)
            ).first()

            # Profile Completion Percentage & SmartJob Unlock
            section_completion = {
                'basic_info': False,
                'skills': False,
                'preferences': False,
                'certifications': False,
                'projects': False,
                'visa_details': False,
                'work_experience': False,
                'education': False
            }

            profile_completion = 0
            if profile_results.picture_url is not None:
                profile_completion += 5
            if profile_results.resume_url is not None:
                profile_completion += 5
            if primary_skills > 0:
                profile_completion += 10
            if secondary_skills > 0:
                profile_completion += 5
            if additional_skills > 0:
                profile_completion += 5

            if preferences_count > 1:
                profile_completion += 20
            elif preferences_count == 1:
                profile_completion += 10

            # project completion - 10 % and project skill - 5%
            if project_count > 0:
                profile_completion += 10
            if project_having_skills_count > 0:
                profile_completion += 5

            if certificate_count > 0:
                profile_completion += 10
            if certificates_having_skills_count > 0:
                profile_completion += 5

            if work_experience_result.work_exp_count > 0:
                profile_completion += 10

            if education_result.edu_count > 0:
                profile_completion += 10

            if profile_completion > 100:
                profile_completion = 100

            unlock_smart_jobs = False
            if profile_results.picture_url is not None and profile_results.resume_url is not None:
                section_completion['basic_info'] = True
            if primary_skills > 0 and secondary_skills > 0:
                section_completion['skills'] = True
            if preferences_count > 0:
                section_completion['preferences'] = True
            if project_count > 0 and project_having_skills_count > 0:
                section_completion['projects'] = True
            if certificate_count > 0:
                section_completion['certifications'] = True
            if visa_result.visa_count > 0:
                section_completion['visa_details'] = True
            if work_experience_result.work_exp_count > 0:
                section_completion['work_experience'] = True
            if education_result.edu_count > 0:
                section_completion['education'] = True

            if profile_results.resume_url is not None and (primary_skills >= 1 and secondary_skills >= 1) \
                    and profile_completion >= 70:
                unlock_smart_jobs = True

            today = datetime.date(datetime.today())

            profile_updated = today - datetime.date(profile_results.update_time)
            profile_not_updated = False
            if profile_updated.days > 180:
                profile_not_updated = True
                unlock_smart_jobs = False

            profile_strength = None
            if profile_completion <= 30:
                profile_strength = 'Poor'
            if (profile_completion > 30) and (profile_completion <= 60):
                profile_strength = 'Intermediate'
            if (profile_completion > 60) and (profile_completion <= 75):
                profile_strength = 'Good'
            if (profile_completion > 75) and (profile_completion <= 100):
                profile_strength = 'Excellent'
            uow.session.close()

            last_updated = profile_updated.days
            if last_updated < 0:
                last_updated = 0
            return {
                'profile_completion': profile_completion,
                'profile_strength': profile_strength,
                'unlock_smart_jobs': unlock_smart_jobs,
                'section_completion': section_completion,
                'profile_not_updated_recently': profile_not_updated,
                'last_updated': last_updated,
                'profile_updated_date': profile_results.update_time.strftime('%Y-%m-%d %H:%M:%S')
            }

    def fetch_candidates_profile_completion(self, uow: PathfinderSQLUoW, candidates: list):
        with uow:
            candidate_dict = dict()
            poor_profile_strength = dict()
            intermediate_profile_strength = dict()
            good_profile_strength = dict()
            excellent_profile_strength = dict()
            for candidate in candidates:
                candidate_dict[candidate.candidate_id] = {}
                candidate_dict[candidate.candidate_id]['picture_url'] = False
                candidate_dict[candidate.candidate_id]['resume_url'] = False
                candidate_dict[candidate.candidate_id]['primary_skill_score'] = 0
                candidate_dict[candidate.candidate_id]['secondary_skill_score'] = 0
                candidate_dict[candidate.candidate_id]['additional_skill_score'] = 0
                candidate_dict[candidate.candidate_id]['preference_score'] = 0
                candidate_dict[candidate.candidate_id]['project_score'] = 0
                candidate_dict[candidate.candidate_id]['project_skill_score'] = 0
                candidate_dict[candidate.candidate_id]['certificate_score'] = 0
                candidate_dict[candidate.candidate_id]['certificate_skill_score'] = 0
                candidate_dict[candidate.candidate_id]['work_experience_score'] = 0
                candidate_dict[candidate.candidate_id]['visa_score'] = 0
                candidate_dict[candidate.candidate_id]['education_score'] = 0
            candidates = tuple(candidate[0] for candidate in candidates)
            # Employee Profile Validation
            # Employee Profile whose picture_url is present
            picture_url_candidate_list = list(uow.session.execute(
                "SELECT candidate_id from candidate where picture_url is not NULL and candidate_id in :candidates;",
                dict(candidates=candidates)
            ))
            for candidate in picture_url_candidate_list:
                candidate_dict[candidate.candidate_id]['picture_url'] = True
            # Employee Profile whose resume_url is present
            resume_url_candidate_list = list(uow.session.execute(
                "SELECT candidate_id from candidate where resume_url is not NULL and candidate_id in :candidates;",
                dict(candidates=candidates)
            ))
            for candidate in resume_url_candidate_list:
                candidate_dict[candidate.candidate_id]['resume_url'] = True

            # Skills Computation
            # Employee Profile primary skills values
            primary_skills_candidate_list = list(uow.session.execute(
                "select candidate_id, Count(*) as total from skill where candidate_id in :candidates "
                "and skill_type = 'primary' group by candidate_id;",
                dict(candidates=candidates)
            ))
            for candidate in primary_skills_candidate_list:
                candidate_dict[candidate.candidate_id]['primary_skill_score'] = candidate.total
            # Employee Profile secondary skills values
            secondary_skills_candidate_list = list(uow.session.execute(
                "select candidate_id, Count(*) as total from skill where candidate_id in :candidates"
                " and skill_type = 'secondary' group by candidate_id;",
                dict(candidates=candidates)
            ))
            for candidate in secondary_skills_candidate_list:
                candidate_dict[candidate.candidate_id]['secondary_skill_score'] = candidate.total
            # Employee Profile additional skills values
            additional_skills_candidate_list = list(uow.session.execute(
                "select candidate_id, Count(*) as total from skill where candidate_id in :candidates "
                "and skill_type not in ('primary', 'secondary') group by candidate_id;",
                dict(candidates=candidates)
            ))
            for candidate in additional_skills_candidate_list:
                candidate_dict[candidate.candidate_id]['additional_skill_score'] += candidate.total

            # Employees Preferences Validation
            # Employee Profile Preference Mapper
            preference_candidate_mapper = dict()
            preference_candidate_list = list(uow.session.execute(
                "select candidate_id, id from preferences where candidate_id in :candidates;",
                dict(candidates=candidates)
            ))
            for candidate in preference_candidate_list:
                preference_candidate_mapper[candidate.id] = candidate.candidate_id
            tables = [
                'account_preferences',
                'function_preferences',
                'grade_preferences',
                'location_preferences',
                'manager_preferences',
                'skill_preferences',
                'role_preferences',
                'title_preferences'
            ]

            # Employee Profile all Preference Mapper
            for preference_id in preference_candidate_list:
                _query = "SELECT SUM(total_row) total from ( "
                for index, preference in enumerate(tables):
                    if index > 0:
                        _query += " UNION ALL "
                    _query += "SELECT CASE WHEN count(*)>0 THEN 1 ELSE 0 END total_row FROM {preference} WHERE preferences_id = '{preference_id}'" \
                        .format(preference=preference, preference_id=preference_id.id)
                _query += " ) as a"
                if len(tables) > 0:
                    _preference_result = uow.session.execute(_query).first()
                    preferences_count = _preference_result.total
                candidate_dict[preference_candidate_mapper[preference_id.id]]['preference_score'] += preferences_count
            # employees have projects
            project_candidates = list(uow.session.execute(
                "SELECT candidate_id, Count(project_id) as project_count FROM project_candidate "
                "where candidate_id in :candidates group by candidate_id",
                dict(candidates=candidates)
            ))
            for candidate in project_candidates:
                candidate_dict[candidate.candidate_id]['project_score'] += candidate.project_count
            # employees and projects assigned where skill greater than 0
            project_skill_candidates = list(uow.session.execute(
                "SELECT candidate_id, Sum(array_length(skills, 1)) as skill_count FROM "
                "project_candidate where candidate_id in :candidates group by candidate_id",
                dict(candidates=candidates)
            ))
            for candidate in project_skill_candidates:
                if candidate.skill_count:
                    candidate_dict[candidate.candidate_id]['project_skill_score'] += candidate.skill_count

            # employees and certificates assigned where skill greater than 0
            certificate_candidates = list(uow.session.execute(
                "SELECT candidate_id, Count(certificate_id) as certificate_count FROM certificate where "
                "candidate_id in :candidates group by candidate_id",
                dict(candidates=candidates)
            ))
            for candidate in certificate_candidates:
                candidate_dict[candidate.candidate_id]['certificate_score'] += candidate.certificate_count

            # employees and certificates assigned where skill greater than 0
            certificate_candidates = list(uow.session.execute(
                "SELECT candidate_id, Sum(array_length(skills, 1)) as skill_count FROM certificate"
                " where candidate_id in :candidates group by candidate_id",
                dict(candidates=candidates)
            ))
            for candidate in certificate_candidates:
                if candidate.skill_count:
                    candidate_dict[candidate.candidate_id]['certificate_skill_score'] += candidate.skill_count

            # Visa Details Check
            visa_result = uow.session.execute(
                "SELECT candidate_id, COUNT(*) as visa_count FROM visa_details where candidate_id in :candidates"
                " group by candidate_id",
                dict(candidates=candidates)
            )
            for candidate in visa_result:
                candidate_dict[candidate.candidate_id]['visa_score'] += candidate.visa_count

            # Work Experience Check
            work_experience_result = uow.session.execute(
                "SELECT candidate_id, COUNT(*) as work_exp_count FROM work_experience "
                "where candidate_id in :candidates group by candidate_id",
                dict(candidates=candidates)
            )
            for candidate in work_experience_result:
                candidate_dict[candidate.candidate_id]['work_experience_score'] += candidate.work_exp_count

            # Education Check
            education_result = uow.session.execute(
                "SELECT candidate_id, COUNT(*) as edu_count FROM education where candidate_id in :candidates"
                " group by candidate_id",
                dict(candidates=candidates)
            )
            for candidate in education_result:
                candidate_dict[candidate.candidate_id]['education_score'] += candidate.edu_count

            profile_completion = 0
            profile_strength = dict()
            candidate_ids = sorted(candidate_dict.keys())
            for candidate in candidate_ids:
                if candidate_dict[candidate]['picture_url']:
                    profile_completion += 5
                if candidate_dict[candidate]['resume_url']:
                    profile_completion += 5
                if candidate_dict[candidate]['primary_skill_score'] > 0:
                    profile_completion += 10
                if candidate_dict[candidate]['secondary_skill_score'] > 0:
                    profile_completion += 5
                if candidate_dict[candidate]['additional_skill_score'] > 0:
                    profile_completion += 5
                if candidate_dict[candidate]['preference_score'] > 1:
                    profile_completion += 20
                elif candidate_dict[candidate]['preference_score'] == 1:
                    profile_completion += 10
                else:
                    profile_completion += 0
                if candidate_dict[candidate]['project_score'] > 0:
                    profile_completion += 10
                if candidate_dict[candidate]['project_skill_score'] > 0:
                    profile_completion += 5
                if candidate_dict[candidate]['certificate_score'] > 0:
                    profile_completion += 10
                if candidate_dict[candidate]['certificate_skill_score'] > 0:
                    profile_completion += 5
                if candidate_dict[candidate]['work_experience_score'] > 0:
                    profile_completion += 10
                if candidate_dict[candidate]['education_score'] > 0:
                    profile_completion += 10
                if profile_completion > 100:
                    profile_completion = 100

                profile = {candidate: candidate_dict[candidate]}
                if profile_completion <= 30:
                    poor_profile_strength.update(profile)
                    profile_strength[candidate] = "Poor"
                if (profile_completion > 30) and (profile_completion <= 60):
                    intermediate_profile_strength.update(profile)
                    profile_strength[candidate] = "Intermediate"
                if (profile_completion > 60) and (profile_completion <= 75):
                    good_profile_strength.update(profile)
                    profile_strength[candidate] = "Good"
                if (profile_completion > 75) and (profile_completion <= 100):
                    excellent_profile_strength.update(profile)
                    profile_strength[candidate] = "Excellent"
                profile_completion = 0
                candidate_dict[candidate]['profile_strength'] = profile_strength
            result = {
                "candidate_data": candidate_dict,
                "poor_profile_strength": poor_profile_strength,
                "intermediate_profile_strength": intermediate_profile_strength,
                "good_profile_strength": good_profile_strength,
                "excellent_profile_strength": excellent_profile_strength
            }
            return result

    def get_profile_completion(self, uow: PathfinderSQLUoW, candidate_id: str, all_candidates: list):
        if candidate_id and candidate_id != '':
            results = self.get_profile_completion_by_candidate_id(candidate_id, uow)
        else:
            results = self.fetch_candidates_profile_completion(uow, all_candidates)
        return results

