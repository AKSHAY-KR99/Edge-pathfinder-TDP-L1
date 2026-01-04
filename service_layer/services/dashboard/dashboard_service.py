import itertools
from datetime import datetime, timedelta

from service_layer.controllers.dashboard.profile_analysis import ProfileAnalysisController
from service_layer.exceptions.tdp_error import TdpErrorMessage as TEM, TdpErrorCode as TEC
from service_layer.exceptions.tdp_exceptions import TdpException
from service_layer.services.entity.dashboard_entity_service import DashboardEntityService
from service_layer.uow.sql_uow.pathfinder_sql_uow import PathfinderSQLUoW
from service_layer.controllers.ds_controller import DSController
from service_layer.controllers.rules_controller import RulesController
from service_layer.services.pathfinder_service import fetch_skill_trends
from typing import List, Tuple, Dict

class DashboardService:

    def __init__(self):
        self.profile_completion_controller = ProfileAnalysisController()

    def fetch_filtered_candidate_data(
        self, uow: PathfinderSQLUoW, start_date: str, end_date: str, location: str, project: str
    ):
        if not start_date and not end_date and not location:
            start_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
            end_date = datetime.now().strftime("%Y-%m-%d")

        if location and project:
            candidates = list(uow.session.execute(
                """
                SELECT candidate_id FROM candidate 
                WHERE update_time::date > :start_date 
                    AND update_time::date <= :end_date
                    AND location_id IN (
                        SELECT id FROM location WHERE LOWER(city)=:location
                    ) AND candidate_id IN (
                        SELECT candidate_id FROM project_candidate WHERE project_id=:project_id
                    )
                """, dict(start_date=start_date,  end_date=end_date, ocation=location, project_id=project)
            ))
        elif start_date and end_date and location:
            candidates = list(uow.session.execute(
                """
                SELECT candidate_id FROM candidate 
                WHERE update_time::date > :start_date 
                    AND update_time::date <= :end_date
                    AND location_id IN (
                        SELECT id FROM location WHERE city=:location
                    )
                """,  dict(start_date=start_date, end_date=end_date, location=location)
            ))
        elif project:
            candidates = list(uow.session.execute(
                """
                SELECT candidate_id FROM candidate 
                WHERE update_time::date > :start_date 
                    AND update_time::date <= :end_date
                    AND candidate_id IN (
                        SELECT candidate_id FROM project_candidate WHERE project_id=:project_id
                    )
                """, dict(start_date=start_date, end_date=end_date, project_id=project)
            ))
        elif location:
            candidates = list(uow.session.execute(
                """
                SELECT candidate_id FROM candidate 
                WHERE location_id IN (SELECT id FROM location WHERE city=:location)
                """, dict(location=location)
            ))
        else:
            candidates = list(uow.session.execute(
                """SELECT candidate_id FROM candidate"""
            ))
        candidate_ids = tuple(candidate.candidate_id for candidate in candidates)
        return candidate_ids

    def fetch_filtered_jobs_data(self, uow: PathfinderSQLUoW, start_date: str, end_date: str, location: str, project: str):
        if not start_date and not end_date and not location:
            start_date = (datetime.now() - timedelta(days=31)).strftime("%Y-%m-%d")
            end_date = datetime.now().strftime("%Y-%m-%d")
        if location and project:
            jobs = list(uow.session.execute(
                """select job_id from job where posted_date::date > :start_date and posted_date::date <= :end_date
                 and location_id in (select id from location where lower(city)=:location) and
                  project_id=:project_id;""",
                dict(start_date=start_date,
                     end_date=end_date,
                     location=location,
                     project_id=project)
            ))
        elif start_date and end_date and location:
            jobs = list(uow.session.execute(
                """select job_id from job where posted_date::date > :start_date and posted_date::date <= :end_date
                 and location_id in (select id from location where city=:location);""",
                dict(start_date=start_date,
                     end_date=end_date,
                     location=location)))
        elif project:
            jobs = list(uow.session.execute(
                """select job_id from job where posted_date::date > :start_date and posted_date::date <= :end_date
                 and project_id=:project_id;""",
                dict(start_date=start_date,
                     end_date=end_date,
                     project_id=project)))
        elif location:
            jobs = list(uow.session.execute(
                """select job_id from job where location_id::text in (select id::text from location where city=:location);""",
                dict(location=location)))
        else:
            jobs = list(uow.session.execute(
                """select job_id from job;"""
            ))

        jobs = tuple(job[0] for job in jobs)
        return jobs

    def fetch_profile_analysis(
        self, uow: PathfinderSQLUoW, profile_type: str, start_date: str, end_date: str,
        location: str, project: str, search_query: str, sort: str, minio_obj
    ):
        """fetch all candidate whose profile are updated"""
        with uow:
            today_date = datetime.now().strftime("%Y-%m-%d")
            # today_date = '2021-09-01'
            all_candidates = list()
            candidates = self.fetch_filtered_candidate_data(uow, start_date, end_date, location, project)
            if not candidates:
                raise TdpException(TEM.DASHBOARD_ZERO_CANDIDATE, TEC.DASHBOARD_ZERO_CANDIDATE)

            preference_candidate_list = DashboardEntityService.get_all_candidate_preferences(candidates, uow)
            skills_candidate_list = DashboardEntityService.get_all_candidate_skills(candidates, uow)
            candidate_title_list = DashboardEntityService.get_all_candidate_tittle(candidates, uow)
            certificate_candidates = DashboardEntityService.get_all_candidates_certificates(candidates, uow)
            visa_candidates = DashboardEntityService.get_all_candidates_visa(candidates, uow)
            workexp_candidates = DashboardEntityService.get_all_workexp_candidates(candidates, uow)
            education_candidates = DashboardEntityService.get_all_education_candidates(candidates, uow)
            resume_candidates = DashboardEntityService.get_all_resume_candidates(candidates, uow)
            picture_url_candidates = DashboardEntityService.get_all_picture_url_candidates(candidates, uow)

            all_candidates.extend(preference_candidate_list)
            all_candidates.extend(skills_candidate_list)
            all_candidates.extend(candidate_title_list)
            all_candidates.extend(certificate_candidates)
            all_candidates.extend(visa_candidates)
            all_candidates.extend(workexp_candidates)
            all_candidates.extend(education_candidates)
            all_candidates.extend(resume_candidates)
            all_candidates.extend(picture_url_candidates)
            total_candidates = list(set(all_candidates))
            profile_data = {
                "resume_candidates": resume_candidates,
                "preference_candidate_list": preference_candidate_list,
                "skills_candidate_list": skills_candidate_list,
                "candidate_title_list": candidate_title_list,
                "certificate_candidates": certificate_candidates,
                "visa_candidates": visa_candidates,
                "workexp_candidates": workexp_candidates,
                "education_candidates": education_candidates,
                "picture_url_candidates": picture_url_candidates
            }
            results = dict()
            if profile_type:
                candidate_ids = tuple(candidate[0] for candidate in profile_data[profile_type])
                query = """
                    SELECT c.candidate_id, c.first_name, c.last_name, c.email, c.title, c.picture_url, 
                        l.city, l.country, l.state, p.project_id, p.project_name, r.role_name 
                    FROM candidate c 
                        LEFT JOIN location l ON  c.location_id=l.id 
                        LEFT JOIN (
                            SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                assignment_end_date, ROW_NUMBER() OVER ( PARTITION BY candidate_id 
                                    ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                ) row_number
                            FROM project_candidate 
                        ) AS p ON p.candidate_id=c.candidate_id
                        LEFT JOIN role r ON r.id::text=c.role_id::text 
                    WHERE c.candidate_id IN :candidate_ids AND p.row_number = 1
                """
                if search_query:
                    search_query = "%" + search_query + "%"
                    query += """ AND c.first_name || ' ' || c.last_name ILIKE :search_string """
                    candidates_results = list(uow.session.execute(
                        query, dict(candidate_ids=candidate_ids, search_string=search_query, today_date=today_date)
                    ))
                else:
                    candidates_results = list(uow.session.execute(
                        query, dict(candidate_ids=candidate_ids, today_date=today_date)
                    ))
                for candidate in candidates_results:
                    results[candidate.candidate_id] = dict()
                    results[candidate.candidate_id]['name'] = candidate.first_name + " " + candidate.last_name
                    results[candidate.candidate_id]['email'] = candidate.email
                    results[candidate.candidate_id]['title'] = candidate.role_name
                    results[candidate.candidate_id]['project_id'] = candidate.project_id
                    results[candidate.candidate_id]['project_name'] = candidate.project_name
                    results[candidate.candidate_id]['location'] = "{},{}".format(candidate.city, candidate.country)
                    picture_url = DashboardEntityService.get_picture_url(minio_obj, candidate)
                    results[candidate.candidate_id]['picture_url'] = picture_url
            if results:
                for candidate_id in results.keys():
                    response = self.profile_completion_controller.get_profile_completion_by_candidate_id(candidate_id, uow)
                    results[candidate_id]['profile_strength'] = response['profile_completion']
            if sort:
                results = sorted(list(results), key=lambda k: k['profile_strength'], reverse=True)
                print(results)
            response = {
                "resume_candidates": len(set(resume_candidates)),
                "updated_user_profile": round(len(total_candidates) / len(candidates) * 100),
                "preference_candidate_list": len(preference_candidate_list),
                "skills_candidate_list": len(skills_candidate_list),
                "candidate_title_list": len(candidate_title_list),
                "certificate_candidates": len(certificate_candidates),
                "visa_candidates": len(visa_candidates),
                "workexp_candidates": len(workexp_candidates),
                "education_candidates": len(education_candidates),
                "picture_url_candidates": len(picture_url_candidates),
                "results": results
            }
            return response

    def fetch_organisation_preference(
            self, entity: str, uow: PathfinderSQLUoW, start_date: str, end_date: str, location: str, project: str
    ):
        """fetch all entity related preference for any organisation"""
        with uow:
            response_data = dict()
            candidates = self.fetch_filtered_candidate_data(uow, start_date, end_date, location, project)
            if candidates:
                if entity == "roles":
                    role_preferences = list(uow.session.execute(
                        """
                        SELECT r.role_name, COUNT(DISTINCT(candidate_id)) AS candidate_count 
                        FROM role r INNER JOIN  role_preferences rp ON r.id = rp.role_id 
                                    INNER JOIN preferences p ON p.id=rp.preferences_id
                        WHERE p.candidate_id in :candidates 
                        GROUP BY r.role_name ORDER BY 2 DESC""", dict(candidates=candidates)
                    ))
                    for role in role_preferences:
                        response_data[role.role_name] = role.candidate_count
                elif entity == "titles":
                    title_preferences = list(uow.session.execute(
                        """
                        SELECT tp.title, COUNT(DISTINCT(candidate_id)) AS candidate_count 
                        FROM title_preferences tp INNER JOIN preferences p ON p.id=tp.preferences_id 
                        WHERE p.candidate_id IN :candidates
                        GROUP BY title""", dict(candidates=candidates)
                    ))
                    for title in title_preferences:
                        response_data[title.title] = title.candidate_count
                elif entity == "functions":
                    function_preferences = list(uow.session.execute(
                        """
                        SELECT f.function_name, COUNT(DISTINCT(candidate_id)) AS candidate_count 
                        FROM function f INNER JOIN function_preferences fp ON f.id = fp.function_id 
                                        INNER JOIN preferences p ON  p.id=fp.preferences_id 
                        WHERE p.candidate_id IN :candidates 
                        GROUP BY f.function_name ORDER BY 2 DESC""", dict(candidates=candidates)
                    ))
                    for function in function_preferences:
                        response_data[function.function_name] = function.candidate_count
                elif entity == "locations":
                    location_preferences = list(uow.session.execute(
                        """
                        SELECT l.city, COUNT(DISTINCT(candidate_id)) AS candidate_count
                        FROM location l 
                            INNER JOIN location_preferences lp ON CAST(l.id AS text) = CAST(lp.location_id AS text) 
                            INNER JOIN preferences p ON p.id=lp.preferences_id 
                        WHERE p.candidate_id IN :candidates 
                        GROUP BY l.city ORDER BY 2 DESC""", dict(candidates=candidates)
                    ))
                    for location in location_preferences:
                        response_data[location.city] = location.candidate_count
                elif entity == "accounts":
                    account_preferences = list(uow.session.execute(
                        """
                        SELECT a.account_name, COUNT(DISTINCT(candidate_id)) AS candidate_count 
                        FROM account a INNER JOIN account_preferences ap ON a.id = ap.account_id 
                                       INNER JOIN preferences p ON p.id=ap.preferences_id 
                        WHERE p.candidate_id IN :candidates 
                        GROUP BY a.account_name ORDER BY 2 DESC""", dict(candidates=candidates)
                    ))
                    for account in account_preferences:
                        response_data[account.account_name] = account.candidate_count
                else:
                    skill_preferences = list(uow.session.execute(
                        """
                        SELECT s.name, COUNT(DISTINCT(p.candidate_id)) AS candidate_count 
                        FROM skill s INNER JOIN skill_preferences sp ON s.name = sp.skill_name 
                                     INNER JOIN preferences p ON p.id=sp.preferences_id
                        WHERE p.candidate_id IN :candidates 
                        GROUP BY s.name ORDER BY 2 DESC""", dict(candidates=candidates)
                    ))
                    for skill in skill_preferences:
                        response_data[skill.name] = skill.candidate_count
            return response_data

    def fetch_organisation_preference_candidates(
        self, entity: str, preference_name: str, uow: PathfinderSQLUoW, start_date: str,
        end_date: str, location: str, project: str, search_query: str, sort: str, minio_obj
    ):
        """fetch all candidates information based on the preference entity and its preference values"""
        with uow:
            results = dict()
            candidates = self.fetch_filtered_candidate_data(uow, start_date, end_date, location, project)
            print(candidates)
            if candidates:
                if entity == "roles":
                    query = list(uow.session.execute(
                        """
                        SELECT c.candidate_id,c.title,c.email, c.first_name, c.last_name, c.picture_url, 
                                p.id as preference_id, rp.role_id, r.role_name as preference_name,
                                c.update_time::date, pc.project_id, pc.project_name, pc.assignment_start_date,
                                pc.assignment_end_date, l.city, l.country, l.state, rl.role_name
                        FROM candidate c
                            LEFT JOIN preferences p ON c.candidate_id=p.candidate_id
                            LEFT JOIN role_preferences as rp ON p.id=rp.preferences_id
                            LEFT JOIN role r ON rp.role_id::varchar=r.id::varchar 
                            LEFT JOIN (
                                SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                    assignment_end_date, ROW_NUMBER() OVER ( PARTITION BY candidate_id 
                                        ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                    ) row_number
                                FROM project_candidate 
                            ) AS pc ON pc.candidate_id=c.candidate_id
                            LEFT JOIN location as l ON c.location_id=l.id 
                            LEFT JOIN role rl ON rl.id::text=c.role_id::text 
                        WHERE p.id is not null 
                            AND r.role_name=:preference_name
                            AND c.candidate_id in :candidates 
                            AND (pc.row_number = 1 or pc.row_number is null)
                        """, dict(candidates=candidates, preference_name=preference_name)
                    ))
                elif entity == "titles":
                    query = list(uow.session.execute(
                        """
                        SELECT tp.title as preference_name, c.title,c.email, c.candidate_id, c.first_name, c.last_name,
                                c.picture_url, p.id as preference_id, c.update_time::date, pc.project_id,
                                pc.project_name, pc.assignment_start_date, pc.assignment_end_date, 
                                l.city, l.country, l.state, r.role_name 
                        FROM candidate c 
                            LEFT JOIN preferences p ON c.candidate_id=p.candidate_id
                            LEFT JOIN title_preferences as tp ON p.id=tp.preferences_id
                            LEFT JOIN (
                                SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                    assignment_end_date, ROW_NUMBER() OVER ( PARTITION BY candidate_id 
                                        ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                    ) row_number
                                FROM project_candidate 
                            ) AS pc ON pc.candidate_id=c.candidate_id
                            LEFT JOIN "location" as l ON c.location_id=l.id 
                            LEFT JOIN role r ON r.id::text=c.role_id::text 
                        WHERE p.id is not null
                            AND tp.title is not null 
                            AND tp.title=:title 
                            AND c.candidate_id in :candidates
                            AND (pc.row_number = 1 or pc.row_number is null)
                        """, dict(candidates=candidates, title=preference_name)
                    ))
                elif entity == "functions":
                    query = list(uow.session.execute(
                        """
                        SELECT c.candidate_id, c.title,c.email, c.first_name, c.last_name, c.picture_url,
                               p.id as preference_id, f.function_name as preference_name,  c.update_time::date,
                               pc.project_id, pc.project_name, pc.assignment_start_date, pc.assignment_end_date,
                               l.city, l.country, l.state, r.role_name
                        FROM candidate c
                            LEFT JOIN preferences p ON c.candidate_id=p.candidate_id
                            LEFT JOIN function_preferences AS fp on p.id=fp.preferences_id
                            LEFT JOIN "function" f ON fp.function_id::varchar=f.id::varchar 
                            LEFT JOIN (
                                SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                    assignment_end_date, ROW_NUMBER() OVER ( PARTITION BY candidate_id 
                                        ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                    ) row_number
                                FROM project_candidate 
                            ) AS pc ON pc.candidate_id=c.candidate_id
                            LEFT JOIN location AS l ON c.location_id=l.id 
                            LEFT JOIN role r ON r.id::text=c.role_id::text 
                        WHERE p.id IS NOT NULL 
                            AND f.function_name IS NOT NULL 
                            AND  f.function_name=:preference_name 
                            AND c.candidate_id IN :candidates
                            AND (pc.row_number = 1 or pc.row_number is null)
                        """, dict(candidates=candidates, preference_name=preference_name)
                    ))
                elif entity == "locations":
                    query = list(uow.session.execute(
                        """
                        SELECT c.candidate_id, c.first_name, c.title,c.email, c.last_name, c.picture_url,
                               p.id AS preference_id, l.city AS preference_name, c.update_time::date,
                               pc.project_id, pc.project_name, pc.assignment_start_date, pc.assignment_end_date, 
                               l.city, l.country, l.state, p.id, r.role_name 
                        FROM candidate c
                            LEFT JOIN preferences p ON c.candidate_id=p.candidate_id
                            LEFT JOIN location_preferences AS lp ON p.id=lp.preferences_id
                            LEFT JOIN location l ON CAST(l.id AS VARCHAR) = CAST(lp.location_id AS VARCHAR) 
                            LEFT JOIN (
                                SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                    assignment_end_date, ROW_NUMBER() OVER ( PARTITION BY candidate_id 
                                        ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                    ) row_number
                                FROM project_candidate 
                            ) AS pc ON pc.candidate_id=c.candidate_id
                            LEFT JOIN role r ON r.id::text=c.role_id::text  
                        WHERE p.id IS NOT NULL 
                            AND l.city IS NOT NULL 
                            AND l.city=:preference_name 
                            AND c.candidate_id IN :candidates
                            AND (pc.row_number = 1 or pc.row_number is null)
                        """, dict(candidates=candidates, preference_name=preference_name)
                    ))
                elif entity == "accounts":
                    query = list(uow.session.execute(
                        """
                        SELECT c.candidate_id, c.first_name, c.title, c.email, c.last_name, c.picture_url,
                               p.id AS preference_id, a.account_name AS preference_name, c.update_time::date,
                               pc.project_id, pc.project_name, pc.assignment_start_date, pc.assignment_end_date,
                               l.city, l.country, l.state, r.role_name
                        FROM candidate c
                            LEFT JOIN preferences p ON c.candidate_id=p.candidate_id
                            LEFT JOIN account_preferences AS ap ON p.id=ap.preferences_id
                            LEFT JOIN "account" a ON ap.account_id::varchar=a.id::varchar 
                            LEFT JOIN (
                                SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                    assignment_end_date, ROW_NUMBER() OVER ( PARTITION BY candidate_id 
                                        ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                    ) row_number
                                FROM project_candidate 
                            ) AS pc ON pc.candidate_id=c.candidate_id
                            LEFT JOIN location AS l ON c.location_id=l.id 
                            LEFT JOIN role r ON r.id::text=c.role_id::text 
                        WHERE p.id IS NOT NULL 
                            AND a.account_name IS NOT NULL 
                            AND a.account_name=:preference_name 
                            AND c.candidate_id in :candidates
                            AND (pc.row_number = 1 or pc.row_number is null)
                        """, dict(candidates=candidates, preference_name=preference_name)
                    ))
                else:
                    query = list(uow.session.execute(
                        """
                        SELECT DISTINCT c.candidate_id, c.first_name, c.email, c.last_name, c.title,
                               c.picture_url, p.id AS preference_id, s.name AS preference_name,
                               c.update_time::date, pc.project_id, pc.project_name, pc.assignment_start_date,
                               pc.assignment_end_date, l.city,l.country, l.state, r.role_name
                        FROM candidate c
                            LEFT JOIN preferences p ON c.candidate_id=p.candidate_id
                            LEFT JOIN skill_preferences AS sp ON p.id=sp.preferences_id
                            LEFT JOIN skill s ON sp.skill_name::varchar=s.name::varchar 
                            LEFT JOIN (
                                SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                    assignment_end_date, ROW_NUMBER() OVER ( PARTITION BY candidate_id 
                                        ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                    ) row_number
                                FROM project_candidate 
                            ) AS pc ON pc.candidate_id=c.candidate_id
                            LEFT JOIN location AS l ON c.location_id=l.id 
                            LEFT JOIN role r ON r.id::text=c.role_id::text 
                        WHERE p.id IS NOT NULL AND s.name IS NOT NULL 
                            AND s.name=:preference_name
                            AND c.candidate_id in :candidates
                            AND (pc.row_number = 1 or pc.row_number is null)
                        """, dict(candidates=candidates, preference_name=preference_name)
                    ))
                for candidate in query:
                    response = self.profile_completion_controller.get_profile_completion(uow, candidate.candidate_id, [])
                    results[candidate.candidate_id] = dict()
                    results[candidate.candidate_id]['name'] = candidate.first_name + " " + candidate.last_name
                    results[candidate.candidate_id]['email'] = candidate.email
                    results[candidate.candidate_id]['title'] = candidate.role_name
                    results[candidate.candidate_id]['preference_name'] = candidate.preference_name
                    results[candidate.candidate_id]['project_id'] = candidate.project_id
                    results[candidate.candidate_id]['project_name'] = candidate.project_name
                    results[candidate.candidate_id]['location'] = candidate.city + "," + candidate.country
                    picture_url = DashboardEntityService.get_picture_url(minio_obj, candidate)
                    results[candidate.candidate_id]['picture_url'] = picture_url
                    results[candidate.candidate_id]['profile_strength'] = response['profile_completion']
            if sort:
                results = sorted(list(results), key=lambda k: k['profile_strength'], reverse=True)
            return results

    # top trending skills summary view
    def fetch_all_skill_trends(self, uow: PathfinderSQLUoW, start_date: str, end_date: str, location: str, project: str):
        """fetch all skills and get the trending skills from it"""
        with uow:
            candidates = self.fetch_filtered_candidate_data(uow, start_date, end_date, location, project)
            if candidates:
                results = list(uow.session.execute(
                    """
                    Select *,
                    Case When demand>Supply then demand-supply else 0 end as deficit, 
                    Case When demand<Supply then supply-demand else 0 end as surplus
                    from (Select skill,Sum(demand) as demand,sum(supply) as supply from (
                    Select skill, Count(distinct job_id) as demand,0 as supply from
                    ( Select unnest(secondary_skills) as skill,job_id from job
                    Union All
                    Select unnest(primary_skills) as skills,job_id from job) AS A
                    Group by skill
                    Union all
                    select name as skill,0 as demand, count(name) as supply from skill 
                    where candidate_id in :candidates group by name) AS A
                    Group by skill order by supply desc) AS A 
                    """,
                    dict(candidates=candidates)
                ))
                de_trending_skill_results = list(uow.session.execute(
                    """
                    Select *,
                    Case When demand>Supply then demand-supply else 0 end as deficit, 
                    Case When demand<Supply then supply-demand else 0 end as surplus
                    from (Select skill,Sum(demand) as demand,sum(supply) as supply from (
                    Select skill, Count(distinct job_id) as demand,0 as supply from
                    ( Select unnest(secondary_skills) as skill,job_id from job
                    Union All
                    Select unnest(primary_skills) as skills,job_id from job) AS A
                    Group by skill
                    Union all
                    select name as skill,0 as demand, count(name) as supply from skill 
                    where candidate_id in :candidates group by name) AS A
                    Group by skill order by supply asc) AS A 
                    """,
                    dict(candidates=candidates)
                ))
                response_dict = {
                    "trending_skills": dict(),
                    "de_trending_skills": dict()
                }
                for data in results:
                    trending_dic = dict()
                    trending_dic[data.skill] = {}
                    trending_dic[data.skill]['demand'] = int(data.demand)
                    trending_dic[data.skill]['supply'] = int(data.supply)
                    trending_dic[data.skill]['surplus'] = int(data.surplus)
                    trending_dic[data.skill]['deficit'] = int(data.deficit)
                    response_dict["trending_skills"].update(trending_dic)
                for data in de_trending_skill_results:
                    if data.supply != 0:
                        de_trending_dic = dict()
                        de_trending_dic[data.skill] = {}
                        de_trending_dic[data.skill]['demand'] = int(data.demand)
                        de_trending_dic[data.skill]['supply'] = int(data.supply)
                        de_trending_dic[data.skill]['surplus'] = int(data.surplus)
                        de_trending_dic[data.skill]['deficit'] = int(data.deficit)
                        response_dict["de_trending_skills"].update(de_trending_dic)
                return response_dict
            return {}

    # top trending skills detail view
    def fetch_skill_trend_based_candidates(self, uow: PathfinderSQLUoW, skill_name: str, start_date: str, end_date: str, location: str,
                                           project: str, search_query: str,minio_obj
                                           ):
        with uow:
            candidate_ids = self.fetch_filtered_candidate_data(uow, start_date, end_date, location, project)
            if candidate_ids:
                query = """
                        SELECT c.candidate_id, c.first_name, c.last_name, c.email, c.title, c.picture_url, l.city, l.country,
                        l.state, pc.project_id, pc.project_name,pc.assignment_start_date,pc.assignment_end_date,
                        r.role_name FROM candidate c 
                        LEFT JOIN (
                            Select candidate_id,assignment_start_date,assignment_end_date,project_id,
                            project_name, rank() over (partition by candidate_id order by assignment_end_date desc,assignment_start_date desc)
                            as ranks FROM project_candidate
                            ) as pc on c.candidate_id=pc.candidate_id
                        LEFT JOIN "location" as l ON c.location_id=l.id 
                        INNER JOIN skill s on s.candidate_id=c.candidate_id 
                        LEFT JOIN role r ON r.id::text=c.role_id::text 
                        WHERE pc.ranks=1 AND c.candidate_id in :candidate_ids and s.name=:skill_name
                """
                if search_query:
                    search_query = "%" + search_query + "%"
                    query += """ AND c.first_name || ' ' || c.last_name ilike :search_string"""
                    candidates = list(uow.session.execute(
                        query,
                        dict(candidate_ids=candidate_ids, skill_name=skill_name, search_string=search_query)
                    ))
                else:
                    candidates = list(uow.session.execute(
                        query,
                        dict(candidate_ids=candidate_ids, skill_name=skill_name)
                    ))
                results = dict()
                for candidate in candidates:
                    results[candidate.candidate_id] = dict()
                    results[candidate.candidate_id]['name'] = candidate.first_name + " " + candidate.last_name
                    results[candidate.candidate_id]['email'] = candidate.email
                    results[candidate.candidate_id]['title'] = candidate.role_name
                    results[candidate.candidate_id]['project_id'] = candidate.project_id
                    results[candidate.candidate_id]['project_name'] = candidate.project_name
                    results[candidate.candidate_id]['location'] = candidate.city + "," + candidate.country
                    picture_url = DashboardEntityService.get_picture_url(minio_obj, candidate)
                    results[candidate.candidate_id]['picture_url'] = picture_url
                return results
            return {}

    # profile strength view
    def fetch_profile_strength_distribution(self, uow: PathfinderSQLUoW, start_date: str, end_date: str, location: str, project: str,
                                            profile_strength: str, search_query: str, sort: str, minio_obj
                                            ):
        with uow:
            # Candidate list
            candidate_ids = self.fetch_filtered_candidate_data(uow, start_date, end_date, location, project)
            if candidate_ids:
                candidates = list(uow.session.execute(
                    "SELECT candidate_id from candidate where candidate_id in :candidate_ids;",
                    dict(candidate_ids=candidate_ids)
                ))
                response = self.profile_completion_controller.get_profile_completion(uow, '', candidates)
                candidate_dict = response['candidate_data']
                poor_profile_strength = response['poor_profile_strength']
                intermediate_profile_strength = response['intermediate_profile_strength']
                good_profile_strength = response['good_profile_strength']
                excellent_profile_strength = response['excellent_profile_strength']
                candidate_count = len(set(candidate_dict))
                if profile_strength == "poor":
                    profile_strength_candidates = poor_profile_strength.keys()
                elif profile_strength == "intermediate":
                    profile_strength_candidates = intermediate_profile_strength.keys()
                elif profile_strength == "good":
                    profile_strength_candidates = good_profile_strength.keys()
                elif profile_strength == "excellent":
                    profile_strength_candidates = excellent_profile_strength.keys()
                else:
                    profile_strength_candidates = []
                try:
                    results = dict()
                    candidate_ids = tuple(profile_strength_candidates)
                    if candidate_ids:
                        query = """
                            SELECT c.candidate_id, c.first_name, c.last_name, c.email, c.title, c.picture_url, 
                                l.city, l.country, l.state, p.project_id, p.project_name, r.role_name 
                            FROM candidate c 
                                LEFT JOIN location l ON  c.location_id=l.id 
                                LEFT JOIN (
                                    SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                        assignment_end_date, ROW_NUMBER() OVER ( PARTITION BY candidate_id 
                                            ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                        ) row_number
                                    FROM project_candidate 
                                ) AS p ON p.candidate_id=c.candidate_id
                                LEFT JOIN role r ON r.id::text=c.role_id::text 
                            WHERE c.candidate_id IN :candidate_ids AND p.row_number = 1
                        """
                        if search_query:
                            search_query = "%" + search_query + "%"
                            query += """ AND c.first_name || ' ' || c.last_name ILIKE :search_string """
                            candidates = list(uow.session.execute(
                                query, dict(candidate_ids=candidate_ids, search_string=search_query)
                            ))
                        else:
                            candidates = list(uow.session.execute(
                                query,
                                dict(candidate_ids=candidate_ids)
                            ))
                        for candidate in candidates:
                            results[candidate.candidate_id] = dict()
                            results[candidate.candidate_id]['name'] = candidate.first_name + " " + candidate.last_name
                            results[candidate.candidate_id]['email'] = candidate.email
                            results[candidate.candidate_id]['title'] = candidate.role_name
                            results[candidate.candidate_id]['project_id'] = candidate.project_id
                            results[candidate.candidate_id]['project_name'] = candidate.project_name
                            results[candidate.candidate_id]['location'] = str(candidate.city) + "," + str(
                                candidate.country)
                            picture_url = DashboardEntityService.get_picture_url(minio_obj, candidate)
                            results[candidate.candidate_id]['picture_url'] = picture_url
                except KeyError:
                    results = []
                if results:
                    for candidate_id in results.keys():
                        response = self.profile_completion_controller.get_profile_completion_by_candidate_id(candidate_id,
                                                                                                        uow)
                        results[candidate_id]['profile_strength'] = response['profile_completion']
                if sort:
                    results = sorted(list(results), key=lambda k: k['profile_strength'], reverse=True)
                result = {
                    "profile_strength_percentages": {
                        "excellent": round(round(len(set(excellent_profile_strength))) * 100 / candidate_count),
                        "good": round(round(len(set(good_profile_strength)) * 100 / candidate_count)),
                        "intermediate": round(round(len(set(intermediate_profile_strength))) * 100 / candidate_count),
                        "poor": round(round(len(set(poor_profile_strength))) * 100 / candidate_count),

                    },
                    "results": results
                }
                return result
            return {}

    # indemand skills view section
    def fetch_interested_skills_specializations(self, uow: PathfinderSQLUoW, start_date: str, end_date: str, location: str,
                                                project: str, skill_interest: str, search_query: str, minio_obj
                                                ):
        """user expressing interest in skill recommendations, new specialization
        created and new skills added """
        with uow:
            reskill_dict = dict()
            candidates = self.fetch_filtered_candidate_data(
                uow, start_date, end_date, location, project
            )
            if candidates:
                interested_skills = list(uow.session.execute(
                    """select skill_name, Count(*) as candidate_count from candidate_interested_skills
                    where candidate_id in :candidates
                     group by skill_name order by candidate_count desc""",
                    dict(candidates=candidates)
                ))
                for skill in interested_skills:
                    reskill_dict[skill.skill_name] = skill.candidate_count
                total_skills = list(uow.session.execute(
                    """SELECT candidate_id from candidate_interested_skills;"""
                ))
                new_specializations = list(uow.session.execute(
                    """select  t1.skills, count(candidate_id) as cnt
                 FROM (SELECT specialization_id as a, string_agg(skill_name::text, ',' ORDER BY skill_name) as skills 
                FROM specialization_skills ss
                group by specialization_id 
                order by specialization_id) t1, specialization s
                where t1.a=s.id
                GROUP BY t1.skills
                order by 2 desc;"""
                ))
                new_skills = list(uow.session.execute(
                    """SELECT name, count(distinct(candidate_id)) AS count
                    FROM   skill s2 
                    WHERE  name = s2.name
                    GROUP  BY name;"""
                ))
                result_dict = dict()
                if skill_interest in reskill_dict.keys():
                    skill_interest_candidates = list(uow.session.execute(
                        """select candidate_id from candidate_interested_skills where skill_name= :skill_interest""",
                        dict(candidate_ids=candidates, skill_interest=skill_interest)
                    ))
                else:
                    skill_interest_candidates = []
                candidate_ids_response_dict = {
                    "total_user_interested_skills": total_skills,
                    "skill_interest": skill_interest_candidates
                }
                try:
                    if skill_interest in reskill_dict.keys():
                        candidate_id = tuple(
                            candidate_id[0] for candidate_id in candidate_ids_response_dict["skill_interest"])
                    else:
                        candidate_id = tuple(
                            candidate_id[0] for candidate_id in candidate_ids_response_dict[skill_interest])
                    if candidate_id:
                        query = """
                               SELECT c.candidate_id, c.first_name, c.last_name, c.email, c.title, c.picture_url, 
                                   l.city, l.country, l.state, p.project_id, p.project_name, r.role_name 
                               FROM candidate c 
                                   LEFT JOIN location l ON  c.location_id=l.id 
                                   LEFT JOIN (
                                       SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                           assignment_end_date, ROW_NUMBER() OVER ( PARTITION BY candidate_id 
                                               ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                           ) row_number
                                       FROM project_candidate 
                                   ) AS p ON p.candidate_id=c.candidate_id
                                   LEFT JOIN role r ON r.id::text=c.role_id::text 
                               WHERE c.candidate_id IN :candidate_ids AND p.row_number = 1
                           """
                        if search_query:
                            search_query = "%" + search_query + "%"
                            query += """ AND c.first_name || ' ' || c.last_name ILIKE :search_string """
                            candidates_list = list(uow.session.execute(
                                query,
                                dict(candidate_ids=candidate_id, search_string=search_query)
                            ))
                        else:
                            candidates_list = list(uow.session.execute(
                                query,
                                dict(candidate_ids=candidate_id)
                            ))

                        for candidate_info in candidates_list:
                            result_dict[candidate_info.candidate_id] = dict()
                            result_dict[candidate_info.candidate_id][
                                'name'] = candidate_info.first_name + " " + candidate_info.last_name
                            result_dict[candidate_info.candidate_id]['email'] = candidate_info.email
                            result_dict[candidate_info.candidate_id]['title'] = candidate_info.role_name
                            result_dict[candidate_info.candidate_id]['project_id'] = candidate_info.project_id
                            result_dict[candidate_info.candidate_id]['project_name'] = candidate_info.project_name
                            result_dict[candidate_info.candidate_id][
                                'location'] = candidate_info.city + "," + candidate_info.country
                            picture_url = DashboardEntityService.get_picture_url(minio_obj, candidate_info)
                            result_dict[candidate_info.candidate_id]['picture_url'] = picture_url
                except KeyError:
                    result_dict = {}
                response_dict = {
                    "interested_skills": reskill_dict,
                    "total_user_interested_skills": len(set(total_skills)),
                    "new_specialization_created": len(new_specializations),
                    "new_specialization_skills": len(set(new_skills)),
                    "results": result_dict
                }
                return response_dict
            return {}

    # user intersted skills section
    def fetch_user_interested_specializations(self, ds_services: DSController, uow: PathfinderSQLUoW, start_date: str,  end_date: str,
                                              location: str, project: str, specialization: str, search_query: str, minio_obj
                                              ):
        with uow:
            candidates = self.fetch_filtered_candidate_data(
                uow, start_date, end_date, location, project
            )
            if candidates:
                specialization_skills = list(uow.session.execute(
                    """select  t1.skills, count(candidate_id) as cnt
                     FROM (SELECT specialization_id as a, string_agg(skill_name::text, ',' ORDER BY skill_name) as skills 
                    FROM specialization_skills ss
                    group by specialization_id 
                    order by specialization_id) t1, specialization s
                    where t1.a=s.id and candidate_id in :candidates
                    GROUP BY t1.skills
                    order by 2 desc;""",
                    dict(candidates=candidates)
                ))
                response_dict = {}
                skills = list()
                count = 0

                for skill in specialization_skills:
                    skills.extend(skill.skills.split(','))
                skills_trend = fetch_skill_trends(list(set(skills)), ds_services)
                for skill in specialization_skills:
                    count += 1
                    skill_list = list()
                    for skill_name in skill.skills.split(","):
                        specializations = {
                            'skill_name': skill_name,
                            'trending': True if skill_name in skills_trend and skills_trend[skill_name] else False,
                        }
                        skill_list.append(specializations)
                    response_dict["specialization{}".format(str(count))] = {}
                    response_dict["specialization{}".format(str(count))]['candidate_count'] = skill.cnt
                    response_dict["specialization{}".format(str(count))]['skills'] = skill_list
                if bool(response_dict):
                    selected_specialization = response_dict.get(specialization)
                    if selected_specialization:
                        response_dict = selected_specialization
                        response_dict['candidate_results'] = {}
                        for specializations_skill in selected_specialization.get('skills'):
                            specialization_skill = specializations_skill.get('skill_name')
                            specialization_ids = list(uow.session.execute(
                                """
                                SELECT specialization_id::text from specialization_skills where skill_name= :skill_name
                                """,
                                dict(skill_name=specialization_skill)
                            ))
                            specialization_ids = tuple(specialization_id[0] for specialization_id in specialization_ids)
                            if specialization_ids:
                                query = """
                                       SELECT c.candidate_id, c.first_name, c.last_name, c.email, c.title, c.picture_url, 
                                           l.city, l.country, l.state, p.project_id, p.project_name, r.role_name 
                                       FROM candidate c 
                                           LEFT JOIN location l ON  c.location_id=l.id 
                                           LEFT JOIN (
                                               SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                                   assignment_end_date, ROW_NUMBER() OVER ( PARTITION BY candidate_id 
                                                       ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                                   ) row_number
                                               FROM project_candidate 
                                           ) AS p ON p.candidate_id=c.candidate_id
                                           LEFT JOIN role r ON r.id::text=c.role_id::text 
                                       WHERE c.candidate_id IN :specialization_id AND p.row_number = 1
                                   """
                                if search_query:
                                    search_query = "%" + search_query + "%"
                                    query += """ AND c.first_name || ' ' || c.last_name ILIKE :search_string """
                                    candidates_query = list(uow.session.execute(
                                        query,
                                        dict(specialization_id=specialization_ids, search_string=search_query)
                                    ))
                                else:
                                    candidates_query = list(uow.session.execute(
                                        query,
                                        dict(specialization_id=specialization_ids)
                                    ))
                                for candidate_info in candidates_query:
                                    candidate_results = dict()
                                    candidate_results[candidate_info.candidate_id] = dict()
                                    candidate_results[candidate_info.candidate_id]['name'] = candidate_info.first_name
                                    candidate_results[candidate_info.candidate_id]['email'] = candidate_info.email
                                    candidate_results[candidate_info.candidate_id]['title'] = candidate_info.role_name
                                    candidate_results[candidate_info.candidate_id][
                                        'project_id'] = candidate_info.project_id
                                    candidate_results[candidate_info.candidate_id][
                                        'project_name'] = candidate_info.project_name
                                    candidate_results[candidate_info.candidate_id][
                                        'location'] = candidate_info.city + "," + candidate_info.country
                                    picture_url = DashboardEntityService.get_picture_url(minio_obj, candidate_info)
                                    candidate_results[candidate_info.candidate_id][
                                        'picture_url'] = picture_url
                                    response_dict['candidate_results'].update(candidate_results)
                return response_dict
            return {}

    # smart jobs summary view section
    def fetch_smart_jobs_list(self, uow: PathfinderSQLUoW, rules_services: RulesController, start_date: str, end_date: str,
                              location: str, project: str, headers: dict
                              ):
        with uow:
            jobs_created_dict = dict()
            jobs_applied_dict = dict()
            hot_jobs_dict = dict()
            response_dict = dict()
            filled_jobs = []
            applied_candidates_dict = dict()
            bench_applied_candidate_dict = dict()
            results = dict()
            jobs = self.fetch_filtered_jobs_data(uow, start_date, end_date, location, project)
            if jobs:
                candidates = rules_services.fetch_candidate_project_status(headers)
                jobs_created_dict["bench"] = dict()
                jobs_created_dict["deploy"] = dict()
                if candidates.get('bench'):
                    jobs_created = list(uow.session.execute(
                        """select count(distinct ap.candidate_id) as candidate_count, jb.title from job jb
                        LEFT JOIN applications ap on jb.job_id = ap.job_id 
                        where ap.application_status='applied' and jb.demand_status != 'Active' and jb.hot_job=False and ap.candidate_id in :bench_candidates
                             and jb.job_id in :jobs group by jb.title;""",
                        dict(jobs=jobs, bench_candidates=tuple(candidates.get("bench")))
                    ))
                    print(jobs_created)
                    filled_jobs.extend(jobs_created)
                    for title in jobs_created:
                        jobs_created_dict["bench"][title.title] = title.candidate_count
                if candidates.get("deployed"):
                    jobs_created_deploy = list(uow.session.execute(
                        """SELECT  count(distinct ap.candidate_id) as candidate_count, jb.title as job_title FROM job jb
                        LEFT JOIN applications ap on jb.job_id = ap.job_id where
                         ap.application_status='applied' and jb.demand_status != 'Active' and jb.hot_job=False and ap.candidate_id in :deploy_candidates
                         and jb.job_id in :jobs group by jb.title;""",
                        dict(jobs=jobs, deploy_candidates=tuple(candidates.get("deployed")))
                    ))
                    filled_jobs.extend(jobs_created_deploy)
                    for deploy_candidate_title in jobs_created_deploy:
                        jobs_created_dict["deploy"][
                            deploy_candidate_title.job_title] = deploy_candidate_title.candidate_count
                hot_jobs = list(uow.session.execute(
                    """select count(distinct(candidate_id)) as candidate_count, j.title from job j inner join applications
                     a on a.job_id=j.job_id where j.hot_job=True  and a.application_status='applied'
                      and j.job_id in :jobs group by title order by candidate_count desc;""",
                    dict(jobs=jobs)
                ))
                filled_jobs.extend(hot_jobs)
                for job in hot_jobs:
                    hot_jobs_dict[job.title] = job.candidate_count
                jobs_applied_dict["bench"] = dict()
                jobs_applied_dict["deploy"] = dict()
                if candidates.get('bench'):
                    applied_bench_candidates = list(uow.session.execute(
                        """SELECT  count(distinct ap.candidate_id) as candidate_count, jb.title as job_title FROM job jb
                        LEFT JOIN applications ap on jb.job_id = ap.job_id where
                         ap.application_status='applied' and ap.candidate_id in :bench_candidates
                         and jb.job_id in :jobs group by jb.title order by candidate_count desc""",
                        dict(jobs=jobs, bench_candidates=tuple(candidates.get("bench")))
                    ))
                    for title in applied_bench_candidates:
                        jobs_applied_dict["bench"][title.job_title] = title.candidate_count
                if candidates.get("deployed"):
                    applied_deployed_candidates = list(uow.session.execute(
                        """SELECT  count(distinct ap.candidate_id) as candidate_count, jb.title as job_title FROM job jb
                        LEFT JOIN applications ap on jb.job_id = ap.job_id where
                         ap.application_status='applied' and ap.candidate_id in :deployed_candidates
                         and jb.job_id in :jobs group by jb.title order by candidate_count desc""",
                        dict(jobs=jobs, deployed_candidates=tuple(candidates.get("deployed")))
                    ))
                    for title in applied_deployed_candidates:
                        jobs_applied_dict["deploy"][title.job_title] = title.candidate_count
                # filled_jobs = [*jobs_created,*jobs_created_deploy]
                jobs_created_dict['deploy'].update(hot_jobs_dict)
                filled_job_count = [job_detail[0] for job_detail in filled_jobs]
                hot_job_count = [hot_job_detail[0] for hot_job_detail in hot_jobs]
                response_dict.update({
                    "total_ijp_jobs": sum(filled_job_count),
                    "filled_jobs": jobs_created_dict,
                    "hot_jobs": hot_jobs_dict,
                    "hot_jobs_count": sum(hot_job_count),
                    "applied_jobs": jobs_applied_dict
                })

            return response_dict

    # career path section
    def fetch_career_path_choosen(self, uow: PathfinderSQLUoW, start_date: str, end_date: str, location: str, project: str,
                                  choosen_career_path: str, search_query: str, minio_obj):
        with uow:
            candidates = self.fetch_filtered_candidate_data(uow, start_date, end_date, location, project)
            if candidates:
                result_dict = {}
                users_new_career_path = list(uow.session.execute(
                    """select candidate_id, Count(distinct(candidate_id)) as count from express_interest_role where active=True group by candidate_id"""
                ))
                candidates_list = [candidate_info[0] for candidate_info in users_new_career_path]
                career_path_details = list(uow.session.execute(
                    """select exp.candidate_id, exp.role_id,r.role_name as choosen_role,r1.role_name as current_role from express_interest_role 
                        exp left join role r ON CAST(exp.role_id AS UUID)=r.id left join candidate c ON c.candidate_id::TEXT=exp.candidate_id::TEXT
                        left join role r1 ON CAST(c.role_id AS UUID)=r1.id where exp.candidate_id in :candidates and active=True;""",
                    dict(candidates=tuple(candidates_list))
                ))
                result_dict["candidate_count"] = len(candidates_list)
                for candidate_info in career_path_details:
                    if result_dict.get(candidate_info.current_role):
                        result_dict[candidate_info.current_role]["candidate_id"].append(candidate_info.candidate_id)
                        result_dict[candidate_info.current_role]["candidate_count"] = len(
                            result_dict[candidate_info.current_role]["candidate_id"])
                    else:
                        result_dict[candidate_info.current_role] = dict()
                        result_dict[candidate_info.current_role]["choosen_path"] = candidate_info.choosen_role
                        result_dict[candidate_info.current_role]["candidate_id"] = []
                        result_dict[candidate_info.current_role]["candidate_id"].append(candidate_info.candidate_id)
                        result_dict[candidate_info.current_role]["candidate_count"] = len(
                            result_dict[candidate_info.current_role]["candidate_id"])
                if choosen_career_path:
                    result_dict['candidate_results'] = {}
                    career_path = choosen_career_path.split("->")
                    if result_dict.get(career_path[0]):
                        candidate_ids = result_dict.get(career_path[0])["candidate_id"]
                        query = """
                               SELECT c.candidate_id, c.first_name, c.last_name, c.email, c.title, c.picture_url, 
                                   l.city, l.country, l.state, p.project_id, p.project_name, r.role_name 
                               FROM candidate c 
                                   LEFT JOIN location l ON  c.location_id=l.id 
                                   LEFT JOIN (
                                       SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                           assignment_end_date, ROW_NUMBER() OVER ( PARTITION BY candidate_id 
                                               ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                           ) row_number
                                       FROM project_candidate 
                                   ) AS p ON p.candidate_id=c.candidate_id
                                   LEFT JOIN role r ON r.id::text=c.role_id::text 
                               WHERE c.candidate_id IN :candidate_id AND p.row_number = 1
                           """
                        if search_query:
                            search_query = "%" + search_query + "%"
                            query += """ AND c.first_name || ' ' || c.last_name ILIKE :search_string """
                            candidates_query = list(uow.session.execute(
                                query,
                                dict(candidate_id=tuple(candidate_ids), search_string=search_query)
                            ))
                        else:
                            candidates_query = list(uow.session.execute(
                                query,
                                dict(candidate_id=tuple(candidate_ids))
                            ))
                        for candidate_info in candidates_query:
                            print(candidate_info.first_name)
                            candidate_results = dict()
                            candidate_results[candidate_info.candidate_id] = dict()
                            candidate_results[candidate_info.candidate_id]['name'] = candidate_info.first_name
                            candidate_results[candidate_info.candidate_id]['email'] = candidate_info.email
                            candidate_results[candidate_info.candidate_id]['title'] = candidate_info.role_name
                            candidate_results[candidate_info.candidate_id]['project_id'] = candidate_info.project_id
                            candidate_results[candidate_info.candidate_id]['project_name'] = candidate_info.project_name
                            candidate_results[candidate_info.candidate_id][
                                'location'] = candidate_info.city + "," + candidate_info.country
                            picture_url = DashboardEntityService.get_picture_url(minio_obj, candidate_info)
                            candidate_results[candidate_info.candidate_id]['picture_url'] = picture_url
                            result_dict['candidate_results'].update(candidate_results)

                return result_dict


    # selected career path
    def fetch_user_selected_career_paths(self, uow: PathfinderSQLUoW, selected_career_path: str, search_query: str,
                                         sort: str, minio_obj
                                         ):
        with uow:
            #candidates = self.fetch_filtered_candidate_data(uow)
            response_dict = dict()
            # @[ PF-2225 ]
            if not selected_career_path:  # in UI, only in popup/modal "selected_career_path" set with some value
                roles_candidate_count = list(uow.session.execute(
                    """
                    SELECT COUNT(c.candidate_id) candidate_count, r.role_name
                    FROM express_interest_role eir
                    LEFT JOIN candidate c on eir.candidate_id = c.candidate_id
                    INNER JOIN role r on r.id = c.role_id and eir.active = true
                    GROUP BY r.id, r.role_name
                    ORDER BY candidate_count DESC, r.role_name;
                    """
                ))
                if roles_candidate_count:
                    for __each_role in roles_candidate_count:
                        response_dict[__each_role.role_name] = __each_role.candidate_count
            else:  # if selected_career_path:
                response_dict['candidate_results'] = {}
                career_paths_candidates_ids = list(uow.session.execute(
                    """
                    SELECT c.candidate_id
                    FROM express_interest_role eir
                    LEFT JOIN candidate c on eir.candidate_id = c.candidate_id
                    INNER JOIN role r on r.id = c.role_id and eir.active = true
                    WHERE r.role_name = :selected_career_path
                    ORDER BY c.candidate_id;
                    """,
                    dict(selected_career_path=selected_career_path)
                ))
                candidate_ids = tuple(__each.candidate_id for __each in career_paths_candidates_ids)
                if candidate_ids:
                    query = """
                            SELECT c.candidate_id, c.first_name, c.last_name, c.email, c.title, c.picture_url, 
                                l.city, l.country, l.state,
                                p.project_id, p.project_name, 
                                r.role_name 
                            FROM candidate c 
                            LEFT JOIN location l ON c.location_id=l.id
                            LEFT JOIN role r ON r.id::text=c.role_id::text
                            LEFT JOIN (
                                  SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                      assignment_end_date, 
                                      ROW_NUMBER() OVER (PARTITION BY candidate_id 
                                                        ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                                        ) row_number
                                  FROM project_candidate 
                            ) AS p ON p.candidate_id=c.candidate_id
                            WHERE c.candidate_id in :candidate_ids AND p.row_number = 1
                            """
                    query_dict = dict(candidate_ids=candidate_ids)
                    if search_query:
                        search_query = "%" + search_query + "%"
                        query += """ AND c.first_name || ' ' || c.last_name ILIKE :search_string """
                        query_dict.update(search_string=search_query)
                    candidates_info = list(uow.session.execute(query, query_dict))
                    if candidates_info:
                        # helper function to get all information of list if candidates
                        candidate_results: dict = self.get_candidate_info(candidates_info, minio_obj)
                        response_dict['candidate_results'].update(candidate_results)
            return response_dict

    # Top Roles To Which Users Selected A Career Path
    def fetch_created_new_paths(self, uow: PathfinderSQLUoW, new_career_path: str, search_query: str, sort: str,
                                minio_obj
                                ):
        with uow:
            #candidates = self.fetch_filtered_candidate_data(uow)
            response_dict = dict()
            # @ [ PF-2225 ]
            if not new_career_path: # in UI, only in popup/modal "new_career_path" set with some value
                roles_candidate_count = list(uow.session.execute(
                    """
                    SELECT COUNT(c.candidate_id) candidate_count, r.role_name
                    FROM express_interest_role eir
                    LEFT JOIN candidate c on eir.candidate_id = c.candidate_id
                    INNER JOIN role r on r.id = eir.role_id and eir.active = true
                    GROUP BY r.id, r.role_name
                    ORDER BY candidate_count DESC, r.role_name;
                    """
                    ))
                if roles_candidate_count:
                    for __each_role in roles_candidate_count:
                        response_dict[__each_role.role_name] = __each_role.candidate_count
            else: #if new_career_path:
                response_dict['candidate_results'] = {}
                career_paths_candidates_ids = list(uow.session.execute(
                    """
                    SELECT c.candidate_id
                    FROM express_interest_role eir
                    LEFT JOIN candidate c on eir.candidate_id = c.candidate_id
                    INNER JOIN role r on r.id = eir.role_id and eir.active = true
                    WHERE r.role_name = :new_career_path
                    ORDER BY c.candidate_id;
                    """,
                    dict(new_career_path=new_career_path)
                    ))
                candidate_ids = tuple(__each.candidate_id for __each in career_paths_candidates_ids)
                if candidate_ids:
                    query = """
                        SELECT c.candidate_id, c.first_name, c.last_name, c.email, c.title, c.picture_url, 
                            l.city, l.country, l.state,
                            p.project_id, p.project_name, 
                            r.role_name 
                        FROM candidate c 
                        LEFT JOIN location l ON c.location_id=l.id
                        LEFT JOIN role r ON r.id::text=c.role_id::text
                        LEFT JOIN (
                              SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                  assignment_end_date, 
                                  ROW_NUMBER() OVER (PARTITION BY candidate_id 
                                                    ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                                    ) row_number
                              FROM project_candidate 
                        ) AS p ON p.candidate_id=c.candidate_id
                        WHERE c.candidate_id in :candidate_ids AND p.row_number = 1
                        """
                    query_dict = dict(candidate_ids=candidate_ids)
                    if search_query:
                        search_query = "%" + search_query + "%"
                        query += """ AND c.first_name || ' ' || c.last_name ILIKE :search_string """
                        query_dict.update(search_string=search_query)
                    candidates_info = list(uow.session.execute(query,query_dict))
                    if candidates_info:
                        # helper function to get all information of list if candidates
                        candidate_results: dict = self.get_candidate_info(candidates_info, minio_obj)
                        response_dict['candidate_results'].update(candidate_results)
            return response_dict

    # indemand skills added by user
    def fetch_in_demand_skill_added_by_user(self, uow: PathfinderSQLUoW, skill_name: str, search_query: str, minio_obj):
        with uow:
            new_skills_added_by_user_dict = dict()
            new_skills_added_by_user = list(uow.session.execute(
                """SELECT name, count(distinct(candidate_id)) AS count
                FROM   skill s2 
                WHERE  name = s2.name
                GROUP  BY name;"""
            ))
            for skill in new_skills_added_by_user:
                if skill.count != 0:
                    new_skills_added_by_user_dict[skill.name] = skill.count
            new_skills = list(uow.session.execute(
                """select distinct(candidate_id) from skill s where name= :skill_name;""",
                dict(skill_name=skill_name)
            ))
            result_dict = dict()
            try:
                candidate_id = tuple(candidate_id[0] for candidate_id in new_skills)
                if candidate_id:
                    query = """
                           SELECT c.candidate_id, c.first_name, c.last_name, c.email, c.title, c.picture_url, 
                               l.city, l.country, l.state, p.project_id, p.project_name, r.role_name 
                           FROM candidate c 
                               LEFT JOIN location l ON  c.location_id=l.id 
                               LEFT JOIN (
                                   SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                       assignment_end_date, ROW_NUMBER() OVER ( PARTITION BY candidate_id 
                                           ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                       ) row_number
                                   FROM project_candidate 
                               ) AS p ON p.candidate_id=c.candidate_id
                               LEFT JOIN role r ON r.id::text=c.role_id::text 
                           WHERE c.candidate_id IN :candidate_ids AND p.row_number = 1
                    """
                    if search_query:
                        search_query = "%" + search_query + "%"
                        query += """ AND c.first_name || ' ' || c.last_name ILIKE :search_string """
                        candidates_list = list(uow.session.execute(
                            query,
                            dict(candidate_ids=candidate_id, search_string=search_query)
                        ))
                    else:
                        candidates_list = list(uow.session.execute(
                            query,
                            dict(candidate_ids=candidate_id)
                        ))
                    for candidate_info in candidates_list:
                        result_dict[candidate_info.candidate_id] = dict()
                        result_dict[candidate_info.candidate_id][
                            'name'] = candidate_info.first_name + " " + candidate_info.last_name
                        result_dict[candidate_info.candidate_id]['email'] = candidate_info.email
                        result_dict[candidate_info.candidate_id]['title'] = candidate_info.role_name
                        result_dict[candidate_info.candidate_id]['project_id'] = candidate_info.project_id
                        result_dict[candidate_info.candidate_id]['project_name'] = candidate_info.project_name
                        result_dict[candidate_info.candidate_id][
                            'location'] = candidate_info.city + "," + candidate_info.country
                        picture_url = DashboardEntityService.get_picture_url(minio_obj, candidate_info)
                        result_dict[candidate_info.candidate_id]['picture_url'] = picture_url
            except KeyError:
                result_dict = {}
            response_dict = {
                "new_skills_added_by_user": new_skills_added_by_user_dict,
                "candidate_results": result_dict
            }
            return response_dict

    # new specializations
    def fetch_new_specializations(self, uow: PathfinderSQLUoW, ds_services: DSController, specialization: str, minio_obj):
        with uow:
            specialization_skills = list(uow.session.execute(
                """select s.specialization_name, t1.skills, count(distinct(candidate_id)) as cnt, s.candidate_id
                 FROM (SELECT specialization_id as a, string_agg(skill_name::text, ',' ORDER BY skill_name) as skills 
                FROM specialization_skills ss
                group by specialization_id
                order by specialization_id) t1, specialization s
                where t1.a=s.id
                GROUP BY t1.skills,s.specialization_name,s.candidate_id
                order by 2 desc;""",
            ))
            response_dict = {}
            skills = list()
            candidate_count_dict = {}
            for skill in specialization_skills:
                skills.extend(skill.skills.split(','))
            skills_trend = fetch_skill_trends(list(set(skills)), ds_services)
            for skill in specialization_skills:
                skill_list = list()
                for skill_name in skill.skills.split(","):
                    specializations = {
                        'skill_name': skill_name,
                        'trending': True if skill_name in skills_trend and skills_trend[skill_name] else False,
                    }
                    skill_list.append(specializations)
                if skill.specialization_name in response_dict:
                    candidate_count = response_dict.get(skill.specialization_name).get('candidate_count')
                    candidate_count += skill.cnt
                    # response_dict[skill.specialization_name]['candidate_count'] = condidate_count
                    response_dict[skill.specialization_name]['skills'].extend(skill_list)
                else:
                    response_dict[skill.specialization_name] = {}
                    # response_dict[skill.specialization_name]['candidate_count'] = skill.cnt
                    response_dict[skill.specialization_name]['skills'] = skill_list
                if skill.specialization_name in candidate_count_dict:
                    if skill.candidate_id not in candidate_count_dict.get(skill.specialization_name).get(
                            'candidate_list'):
                        candidate_count_dict[skill.specialization_name]['candidate_list'].append(skill.candidate_id)
                    candidates = candidate_count_dict.get(skill.specialization_name)['candidate_list']
                    response_dict[skill.specialization_name]['candidate_count'] = len(candidates)
                else:
                    candidate_count_dict[skill.specialization_name] = {}
                    candidate_count_dict[skill.specialization_name]['candidate_list'] = [skill.candidate_id]
                    candidates = candidate_count_dict.get(skill.specialization_name)['candidate_list']
                    response_dict[skill.specialization_name]['candidate_count'] = len(candidates)

            if bool(response_dict) and specialization != '':
                selected_specialization = response_dict.get(specialization)
                if selected_specialization:
                    response_dict = selected_specialization
                    response_dict['candidate_results'] = {}
                    for specializations_skill in selected_specialization.get('skills'):
                        specialization_skill = specializations_skill.get('skill_name')
                        specialization_ids = list(uow.session.execute(
                            """
                            SELECT specialization_id::text from specialization_skills where skill_name= :skill_name
                            """,
                            dict(skill_name=specialization_skill)
                        ))
                        specialization_ids = tuple(specialization_id[0] for specialization_id in specialization_ids)
                        if specialization_ids:
                            candidates_query = list(uow.session.execute(
                                """
                                SELECT s.candidate_id,c.first_name, c.last_name, c.email, c.title, c.picture_url, l.city, l.country, l.state,
                                p.project_id, p.project_name,r.role_name FROM specialization s 
                                LEFT JOIN candidate c on c.candidate_id =s.candidate_id 
                                LEFT JOIN location l on c.location_id=l.id
                                LEFT JOIN (
                                  SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                      assignment_end_date, ROW_NUMBER() OVER ( PARTITION BY candidate_id 
                                          ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                      ) row_number
                                  FROM project_candidate 
                                ) AS p ON p.candidate_id=c.candidate_id
                                LEFT JOIN role r ON r.id::text=c.role_id::text where s.id in :specialization_id  AND p.row_number = 1;
                            """,
                                dict(specialization_id=specialization_ids)
                            ))
                            if candidates_query:
                                for candidate_info in candidates_query:
                                    candidate_results = dict()
                                    candidate_results[candidate_info.candidate_id] = dict()
                                    candidate_results[candidate_info.candidate_id]['name'] = candidate_info.first_name
                                    candidate_results[candidate_info.candidate_id]['email'] = candidate_info.email
                                    candidate_results[candidate_info.candidate_id]['title'] = candidate_info.role_name
                                    candidate_results[candidate_info.candidate_id][
                                        'project_id'] = candidate_info.project_id
                                    candidate_results[candidate_info.candidate_id][
                                        'project_name'] = candidate_info.project_name
                                    candidate_results[candidate_info.candidate_id][
                                        'location'] = candidate_info.city + "," + candidate_info.country
                                    picture_url = DashboardEntityService.get_picture_url(minio_obj, candidate_info)
                                    candidate_results[candidate_info.candidate_id]['picture_url'] = picture_url
                                response_dict['candidate_results'].update(candidate_results)
            return response_dict

    # smart jobs detail view
    def fetch_smart_jobs_details_service(self, uow: PathfinderSQLUoW, rules_services: RulesController, status: str, start_date: str, end_date: str, location: str,
                                         project: str, headers, job, search_query: str, sort: str, minio_obj
                                         ):
        with uow:
            jobs_created_dict = dict()
            jobs_applied_dict = dict()
            hot_jobs_dict = dict()
            response_dict = dict()
            results = dict()
            jobs = self.fetch_filtered_jobs_data(uow, start_date, end_date, location, project)
            if jobs:
                candidates = rules_services.fetch_candidate_project_status(headers)
                jobs_created_dict["bench"] = dict()
                jobs_created_dict["deploy"] = dict()
                if candidates.get("bench"):
                    jobs_created = list(uow.session.execute(
                        """select count(distinct(candidate_id)) as candidate_count, title, ,STRING_AGG(ap.candidate_id,',') as candidate_id from job jb
                        LEFT JOIN applications ap on jb.job_id = ap.job_id 
                        where ap.application_status='applied' and jb.demand_status != 'Active' and ap.candidate_id in :bench_candidates
                             and jb.job_id in :jobs group by jb.title;""",
                        dict(jobs=jobs, bench_candidates=tuple(candidates.get("bench")))
                    ))
                    for title in jobs_created:
                        jobs_created_dict["bench"][title.title] = [title.candidate_id, title.candidate_count]
                if candidates.get("deployed"):
                    jobs_created_deploy = list(uow.session.execute(
                        """select count(distinct(candidate_id)) as candidate_count, title,STRING_AGG(ap.candidate_id,',') as candidate_id from job jb
                        LEFT JOIN applications ap on jb.job_id = ap.job_id 
                        where ap.application_status='applied' and jb.demand_status != 'Active' and ap.candidate_id in :deploy_candidates
                             and jb.job_id in :jobs group by jb.title;""",
                        dict(jobs=jobs, deploy_candidates=tuple(candidates.get("deployed")))
                    ))
                    for deploy_candidate_title in jobs_created_deploy:
                        jobs_created_dict["deploy"][deploy_candidate_title.title] = [
                            deploy_candidate_title.candidate_id, deploy_candidate_title.candidate_count]
                hot_jobs = list(uow.session.execute(
                    """select count(distinct(candidate_id)) as candidate_count, STRING_AGG(a.candidate_id,',') as candidate_id, j.title from job j 
                        inner join applications a on a.job_id=j.job_id where j.hot_job=True  and a.application_status='applied'
                        and j.job_id in :jobs group by title order by candidate_count desc;""",
                    dict(jobs=jobs)
                ))
                for hot_jobs_title in hot_jobs:
                    jobs_created_dict["deploy"][hot_jobs_title.title] = [hot_jobs_title.candidate_id, hot_jobs_title.candidate_count]
                result_dict = dict()
                candidate_results = dict()
                if status:
                    filled_job_dict = jobs_created_dict.get(status)
                    for title, count in filled_job_dict.items():
                        result_dict[title] = count[1]
                if status and job:
                    filled_job_dict = jobs_created_dict.get(status)
                    if filled_job_dict:
                        candidates = filled_job_dict.get(job)
                        candidates_ids = tuple(candidate_id for candidate_id in candidates[0].split(','))
                        if candidates_ids:
                            query = """
                                   SELECT c.candidate_id, c.first_name, c.last_name, c.email, c.title, c.picture_url, 
                                       l.city, l.country, l.state, p.project_id, p.project_name, r.role_name 
                                   FROM candidate c 
                                       LEFT JOIN location l ON  c.location_id=l.id 
                                       LEFT JOIN (
                                           SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                               assignment_end_date, ROW_NUMBER() OVER ( PARTITION BY candidate_id 
                                                   ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                               ) row_number
                                           FROM project_candidate 
                                       ) AS p ON p.candidate_id=c.candidate_id
                                       LEFT JOIN role r ON r.id::text=c.role_id::text 
                                   WHERE c.candidate_id IN :candidate_ids AND (p.row_number = 1 or p.row_number is null)
                            """
                            if search_query:
                                search_query = "%" + search_query + "%"
                                query += """ AND c.first_name || ' ' || c.last_name ILIKE :search_string """
                                candidates_list = list(uow.session.execute(
                                    query,
                                    dict(candidate_ids=candidates_ids, search_string=search_query)
                                ))
                            else:
                                candidates_list = list(uow.session.execute(
                                    query,
                                    dict(candidate_ids=candidates_ids)
                                ))
                            for candidate_info in candidates_list:
                                candidate_results[candidate_info.candidate_id] = dict()
                                candidate_results[candidate_info.candidate_id][
                                    'name'] = candidate_info.first_name + " " + candidate_info.last_name
                                candidate_results[candidate_info.candidate_id]['email'] = candidate_info.email
                                candidate_results[candidate_info.candidate_id]['title'] = candidate_info.role_name
                                candidate_results[candidate_info.candidate_id]['project_id'] = candidate_info.project_id
                                candidate_results[candidate_info.candidate_id][
                                    'project_name'] = candidate_info.project_name
                                candidate_results[candidate_info.candidate_id][
                                    'location'] = candidate_info.city + "," + candidate_info.country
                                picture_url = DashboardEntityService.get_picture_url(minio_obj, candidate_info)
                                candidate_results[candidate_info.candidate_id]['picture_url'] = picture_url
                if candidate_results:
                    for candidate_id in candidate_results.keys():
                        response = self.profile_completion_controller.get_profile_completion(uow, candidate_id, [])
                        candidate_results[candidate_id]['profile_strength'] = response['profile_completion']
                if sort:
                    candidate_results = sorted(list(candidate_results), key=lambda k: k['profile_strength'],
                                               reverse=True)
                return {
                    "filled_jobs": result_dict,
                    "results": candidate_results
                }

    # applied smart jobs details view
    def fetch_smart_jobs_applied_details_service(self, uow: PathfinderSQLUoW, rules_services: RulesController, status: str, start_date: str, end_date: str,
                                                 location: str, project: str, headers, job, search_query: str, sort: str, minio_obj
                                                 ):
        with uow:
            jobs_created_dict = dict()
            jobs_applied_dict = dict()
            hot_jobs_dict = dict()
            response_dict = dict()
            results = dict()
            jobs_applied_dict["bench"] = dict()
            jobs_applied_dict["deploy"] = dict()
            jobs = self.fetch_filtered_jobs_data(uow, start_date, end_date, location, project)
            if jobs:
                candidates = rules_services.fetch_candidate_project_status(headers)
                if candidates.get('bench'):
                    applied_bench_candidates = list(uow.session.execute(
                        """SELECT  count(distinct(candidate_id)) as candidate_count, jb.title as job_title FROM job jb
                        LEFT JOIN applications ap on jb.job_id = ap.job_id where
                         ap.application_status='applied' and ap.candidate_id in :bench_candidates
                         and jb.job_id in :jobs group by jb.title """,
                        dict(jobs=jobs, bench_candidates=tuple(candidates.get("bench")))
                    ))
                    for title in applied_bench_candidates:
                        jobs_applied_dict["bench"][title.job_title] = title.candidate_count
                if candidates.get("deployed"):
                    applied_deployed_candidates = list(uow.session.execute(
                        """SELECT  count(distinct(candidate_id)) as candidate_count, jb.title as job_title FROM job jb
                        LEFT JOIN applications ap on jb.job_id = ap.job_id where
                         ap.application_status='applied' and ap.candidate_id in :deployed_candidates
                         and jb.job_id in :jobs group by jb.title """,
                        dict(jobs=jobs, deployed_candidates=tuple(candidates.get("deployed")))
                    ))
                    for title in applied_deployed_candidates:
                        jobs_applied_dict["deploy"][title.job_title] = title.candidate_count
                result_dict = dict()
                candidate_results = dict()
                if status:
                    filled_job_dict = jobs_applied_dict.get(status)
                    for title, count in filled_job_dict.items():
                        result_dict[title] = count
                if status and job:
                    if status == 'deploy':
                        status = 'deployed'
                    candidates_status = candidates.get(status)

                    candidates_lst = list(uow.session.execute(
                        """SELECT DISTINCT(candidate_id) FROM job jb
                        LEFT JOIN applications ap on jb.job_id = ap.job_id where
                         ap.application_status='applied' and ap.candidate_id in :deployed_candidates
                         and jb.title=:jobs""",
                        dict(jobs=job, deployed_candidates=tuple(candidates_status))
                    ))
                    candidates_ids = tuple(candidate_id[0] for candidate_id in candidates_lst)
                    if candidates_ids:
                        query = """
                               SELECT c.candidate_id, c.first_name, c.last_name, c.email, c.title, c.picture_url, 
                                   l.city, l.country, l.state, p.project_id, p.project_name, r.role_name 
                               FROM candidate c 
                                   LEFT JOIN location l ON  c.location_id=l.id 
                                   LEFT JOIN (
                                       SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                           assignment_end_date, ROW_NUMBER() OVER ( PARTITION BY candidate_id 
                                               ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                           ) row_number
                                       FROM project_candidate 
                                   ) AS p ON p.candidate_id=c.candidate_id
                                   LEFT JOIN role r ON r.id::text=c.role_id::text 
                               WHERE c.candidate_id IN :candidate_ids AND p.row_number = 1
                        """
                        if search_query:
                            search_query = "%" + search_query + "%"
                            query += """ AND c.first_name || ' ' || c.last_name ILIKE :search_string """
                            candidates_list = list(uow.session.execute(
                                query,
                                dict(candidate_ids=candidates_ids, search_string=search_query)
                            ))
                        else:
                            candidates_list = list(uow.session.execute(
                                query,
                                dict(candidate_ids=tuple(candidates_ids))
                            ))
                        for candidate_info in candidates_list:
                            candidate_results[candidate_info.candidate_id] = dict()
                            candidate_results[candidate_info.candidate_id][
                                'name'] = candidate_info.first_name + " " + candidate_info.last_name
                            candidate_results[candidate_info.candidate_id]['email'] = candidate_info.email
                            candidate_results[candidate_info.candidate_id]['title'] = candidate_info.role_name
                            candidate_results[candidate_info.candidate_id]['project_id'] = candidate_info.project_id
                            candidate_results[candidate_info.candidate_id]['project_name'] = candidate_info.project_name
                            candidate_results[candidate_info.candidate_id][
                                'location'] = candidate_info.city + "," + candidate_info.country
                            picture_url = DashboardEntityService.get_picture_url(minio_obj, candidate_info)
                            candidate_results[candidate_info.candidate_id]['picture_url'] = picture_url
                if candidate_results:
                    for candidate_id in candidate_results.keys():
                        response = self.profile_completion_controller.get_profile_completion(uow, candidate_id, [])
                        candidate_results[candidate_id]['profile_strength'] = response['profile_completion']
                if sort:
                    candidate_results = sorted(list(candidate_results), key=lambda k: k['profile_strength'],
                                               reverse=True)
                return {
                    "filled_jobs": result_dict,
                    "results": candidate_results
                }

    # total filled jobs detail view
    def fetch_filled_smart_jobs_details_service(self, uow: PathfinderSQLUoW, rules_services: RulesController, start_date: str, end_date: str, location: str,
                                                project: str, headers, job, search_query: str, sort: str, minio_obj
                                                ):
        with uow:
            filled_jobs_dict = dict()
            candidate_ids_dict = dict()
            jobs = self.fetch_filtered_jobs_data(uow, start_date, end_date, location, project)
            if jobs:
                candidates = self.fetch_filtered_candidate_data(uow, start_date, end_date, location, project)
                jobs_created = list(uow.session.execute(
                    """select count(distinct ap.candidate_id) as candidate_count, title, STRING_AGG(ap.candidate_id,',') as candidate_id from job jb
                    LEFT JOIN applications ap on jb.job_id = ap.job_id 
                    where ap.application_status='applied' and jb.demand_status != 'Active' and ap.candidate_id in :bench_candidates
                         and jb.job_id in :jobs group by title;""",
                    dict(jobs=jobs, bench_candidates=tuple(candidates))
                ))
                for title in jobs_created:
                    filled_jobs_dict[title.title] = [title.candidate_id, title.candidate_count]
                hot_jobs = list(uow.session.execute(
                    """select count(distinct(candidate_id)) as candidate_count, j.title,STRING_AGG(a.candidate_id,',') as candidate_id from job j inner join applications
                     a on a.job_id=j.job_id where j.hot_job=True  and a.application_status='applied'
                      and j.job_id in :jobs group by title order by candidate_count desc;""",
                    dict(jobs=jobs)
                ))
                for title in hot_jobs:
                    filled_jobs_dict[title.title] = [title.candidate_id, title.candidate_count]
                result_dict = dict()
                if job:
                    if filled_jobs_dict:
                        candidates = filled_jobs_dict.get(job)
                        candidate_ids = tuple(candidate_id for candidate_id in candidates[0].split(','))
                        if candidate_ids:
                            query = """
                                   SELECT c.candidate_id, c.first_name, c.last_name, c.email, c.title, c.picture_url, 
                                       l.city, l.country, l.state, p.project_id, p.project_name, r.role_name 
                                   FROM candidate c 
                                       LEFT JOIN location l ON  c.location_id=l.id 
                                       LEFT JOIN (
                                           SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                               assignment_end_date, ROW_NUMBER() OVER ( PARTITION BY candidate_id 
                                                   ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                               ) row_number
                                           FROM project_candidate 
                                       ) AS p ON p.candidate_id=c.candidate_id
                                       LEFT JOIN role r ON r.id::text=c.role_id::text 
                                   WHERE c.candidate_id IN :candidate_ids AND (p.row_number = 1 or p.row_number is null)
                            """
                            if search_query:
                                search_query = "%" + search_query + "%"
                                query += """ AND c.first_name || ' ' || c.last_name ILIKE :search_string """
                                candidates_list = list(uow.session.execute(
                                    query,
                                    dict(candidate_ids=candidate_ids, search_string=search_query)
                                ))
                            else:
                                candidates_list = list(uow.session.execute(
                                    query,
                                    dict(candidate_ids=candidate_ids)
                                ))
                            for candidate_info in candidates_list:
                                result_dict[candidate_info.candidate_id] = dict()
                                result_dict[candidate_info.candidate_id][
                                    'name'] = candidate_info.first_name + " " + candidate_info.last_name
                                result_dict[candidate_info.candidate_id]['email'] = candidate_info.email
                                result_dict[candidate_info.candidate_id]['title'] = candidate_info.role_name
                                result_dict[candidate_info.candidate_id]['project_id'] = candidate_info.project_id
                                result_dict[candidate_info.candidate_id]['project_name'] = candidate_info.project_name
                                result_dict[candidate_info.candidate_id][
                                    'location'] = candidate_info.city + "," + candidate_info.country
                                picture_url = DashboardEntityService.get_picture_url(minio_obj, candidate_info)
                                result_dict[candidate_info.candidate_id]['picture_url'] = picture_url

                if result_dict:
                    for candidate_id in result_dict.keys():
                        response = self.profile_completion_controller.get_profile_completion(uow, candidate_id, [])
                        result_dict[candidate_id]['profile_strength'] = response['profile_completion']

                for title, count in filled_jobs_dict.items():
                    filled_jobs_dict[title] = count[1]
                if sort:
                    result_dict = sorted(list(result_dict), key=lambda k: k['profile_strength'], reverse=True)
                return {
                    "filled_jobs": filled_jobs_dict,
                    "results": result_dict
                }

    # hot filled jobs details view
    def fetch_hot_smart_jobs_details_service(self, uow: PathfinderSQLUoW, start_date: str, end_date: str, location: str, project: str,
                                             job, search_query: str, sort: str, minio_obj
                                             ):
        with uow:
            hot_jobs_dict = dict()
            jobs = self.fetch_filtered_jobs_data(uow, start_date, end_date, location, project)
            if jobs:
                hot_jobs = list(uow.session.execute(
                    """select count(distinct(candidate_id)) as candidate_count, j.title ,STRING_AGG(a.candidate_id,',') as candidate_id  from job j inner join applications
                     a on a.job_id=j.job_id where j.hot_job=True  and a.application_status='applied'
                      and j.job_id in :jobs group by title order by candidate_count desc;""",
                    dict(jobs=jobs)
                ))
                for hot_job in hot_jobs:
                    hot_jobs_dict[hot_job.title] = [hot_job.candidate_id, hot_job.candidate_count]
                result_dict = dict()
                if job:
                    if hot_jobs_dict:
                        candidates = hot_jobs_dict.get(job)
                        candidates_ids = tuple(candidate_id for candidate_id in candidates[0].split(','))
                        if candidates_ids:
                            query = """
                                   SELECT c.candidate_id, c.first_name, c.last_name, c.email, c.title, c.picture_url, 
                                       l.city, l.country, l.state, p.project_id, p.project_name, r.role_name 
                                   FROM candidate c 
                                       LEFT JOIN location l ON  c.location_id=l.id 
                                       LEFT JOIN (
                                           SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                               assignment_end_date, ROW_NUMBER() OVER ( PARTITION BY candidate_id 
                                                   ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                               ) row_number
                                           FROM project_candidate 
                                       ) AS p ON p.candidate_id=c.candidate_id
                                       LEFT JOIN role r ON r.id::text=c.role_id::text 
                                   WHERE c.candidate_id IN :candidate_ids AND p.row_number = 1
                            """
                            if search_query:
                                search_query = "%" + search_query + "%"
                                query += """ AND c.first_name || ' ' || c.last_name ILIKE :search_string """
                                candidates_list = list(uow.session.execute(
                                    query,
                                    dict(candidate_ids=candidates_ids, search_string=search_query)
                                ))
                            else:
                                candidates_list = list(uow.session.execute(
                                    query,
                                    dict(candidate_ids=candidates_ids)
                                ))
                            for candidate_info in candidates_list:
                                result_dict[candidate_info.candidate_id] = dict()
                                result_dict[candidate_info.candidate_id][
                                    'name'] = candidate_info.first_name + " " + candidate_info.last_name
                                result_dict[candidate_info.candidate_id]['email'] = candidate_info.email
                                result_dict[candidate_info.candidate_id]['title'] = candidate_info.role_name
                                result_dict[candidate_info.candidate_id]['project_id'] = candidate_info.project_id
                                result_dict[candidate_info.candidate_id]['project_name'] = candidate_info.project_name
                                result_dict[candidate_info.candidate_id][
                                    'location'] = candidate_info.city + "," + candidate_info.country
                                picture_url = DashboardEntityService.get_picture_url(minio_obj, candidate_info)
                                result_dict[candidate_info.candidate_id]['picture_url'] = picture_url
                if result_dict:
                    for candidate_id in result_dict.keys():
                        response = self.profile_completion_controller.get_profile_completion(uow, candidate_id, [])
                        result_dict[candidate_id]['profile_strength'] = response['profile_completion']

                filled_hot_jobs_dict = dict()
                for title, count in hot_jobs_dict.items():
                    filled_hot_jobs_dict[title] = count[1]
                if sort:
                    result_dict = sorted(list(result_dict), key=lambda k: k['profile_strength'], reverse=True)
                return {
                    "filled_jobs": filled_hot_jobs_dict,
                    "results": result_dict
                }

    def get_unique_skills(self, specialization_skills_count: List[object], skill_separator="<->") -> list:
        """
        It will return list of unique skills.
        Parameters:
            specialization_skills_count (list): required -> list(sql query output),
            skill_separator (str): optional -> default
        Object Structure of specialization_skills_count in details:
            specialization_skills_count.count : str
            specialization_skills_count.com_skill : int
            eg,
                [(4, 'Data Management<->Manual Testing<->Python<->Shell Scripting'), (4, 'Java<->Maven'), (3, 'Apache Maven<->Java')]
        Returns:
            type: List[str]
        Example:
            ['Manual Testing', 'Java', 'Shell Scripting', 'Maven', 'Apache Maven', 'Data Management', 'Python']
        Raises:
            None
        """
        skill_list_of_list = [__each_skill.split(skill_separator) for __each_skill in
                              [__each.com_skill for __each in specialization_skills_count]]
        return list(set(itertools.chain(*skill_list_of_list)))

    def get_list_of_specialization(self, response_dict: Dict, specialization_skills_count: List[object],
                                       skills_trend: Dict[str, bool], skill_separator="<->"):
        """
        Parameters:
            response_dict(dict) : required -> empty dict,
            specialization_skills_count(list) : required ->  list(sql query output),
            skills_trend (dict): required -> object created from fetch_skill_trends(),
            skill_separator (str) : optional -> default
        Object Structure of specialization_skills_count in details:
            specialization_skills_count.count : str
            specialization_skills_count.com_skill : int
            eg,
                [(4, 'Data Management<->Manual Testing<->Python<->Shell Scripting'), (4, 'Java<->Maven'), (3, 'Apache Maven<->Java')]
        Object Structure of skills_trend:
            eg,
                {'Python':True, 'Java':False}
        Returns:
            None
        Example:
            {"Specialization-1":
                {"name":"Specialization-1",
                "candidate_count":1,
                "skills":
                    [{"skill_name":"Python", trending:True},
                    {"skill_name":"Java",trending:False}]
                }
            ,
            ....
            }
        Raises:
            None
        """
        for idx, __each in enumerate(specialization_skills_count):
            response_dict['Specialization-{}'.format(idx + 1)] = {}
            response_dict['Specialization-{}'.format(idx + 1)]['name'] = 'Specialization - {}'.format(idx + 1)
            response_dict['Specialization-{}'.format(idx + 1)]['candidate_count'] = __each.count
            response_dict['Specialization-{}'.format(idx + 1)]['skills'] = \
                [{"skill_name": __each_skill,
                  "trending": skills_trend[__each_skill] if __each_skill in skills_trend
                                                            and skills_trend[__each_skill] else False} for
                 __each_skill in __each.com_skill.split(skill_separator)]

    def get_candidate_info(self, candidates_info: List[object], minio_obj: object) -> dict:
        """
        Parameters:
            candidates_info (list) : required ->  list(sql query output),
            minio_obj (object) : required
        Object structure of candidates_info in details:
            candidates_info.candidate_id
            candidates_info.first_name
            candidates_info.last_name
            candidates_info.email
            candidates_info.title
            candidates_info.picture_url
            candidates_info.city
            candidates_info.country
            candidates_info.state
            candidates_info.project_id
            candidates_info.project_name
            candidates_info.role_name
        Returns:
            type: Dict[str,Dict[str,str]]
            response:
                {"candidate_id":{"name":"", "email":"", "title":"", "project_id":"",
                    "project_name":"", "location":"", "picture_url":""}}
        Example:
            {
            "EN1004":{"name":"Yejas", "email":"yejas.a@edgenetworks.in",
                    "title": "Solution Consultant II - Software Testing",
                    "project_id":"EN1067-BigTree Entertainment Pvt Ltd",
                    "project_name":"BigTree Entertainment Pvt Ltd Manager","location":"Gurgaon,India",
                    "picture_url":"http://<direct_link>"}
            ,..
            }
        Raises:
            None
        """
        candidate_results = dict()
        for candidate_info in candidates_info:
            if candidate_info.candidate_id in candidate_results:
                continue
            candidate_results[candidate_info.candidate_id] = dict()
            candidate_results[candidate_info.candidate_id]['name'] = candidate_info.first_name
            candidate_results[candidate_info.candidate_id]['email'] = candidate_info.email
            candidate_results[candidate_info.candidate_id]['title'] = candidate_info.role_name
            candidate_results[candidate_info.candidate_id]['project_id'] = candidate_info.project_id
            candidate_results[candidate_info.candidate_id][
                'project_name'] = candidate_info.project_name
            candidate_results[candidate_info.candidate_id][
                'location'] = candidate_info.city + "," + candidate_info.country
            picture_url = DashboardEntityService.get_picture_url(minio_obj, candidate_info)
            if not picture_url:
                candidate_results[candidate_info.candidate_id]['picture_url'] = ""
            else:
                candidate_results[candidate_info.candidate_id]['picture_url'] = picture_url
        return candidate_results

    def fetch_specializations(
            self,
            uow: PathfinderSQLUoW,
            ds_services: DSController,
            specialization_skills: str,
            skill_set: list,
            minio_obj,
            skill_separator="<->"
        ):
        with uow:
            response_dict = {}
            # @ [ PF-2168 ] # in UI, only in popup/modal "skill_set" set with some value
            if not skill_set:
                specialization_skills_count = list(uow.session.execute(
                    """
                    WITH custom_two AS(
                        WITH custom AS(
                            SELECT custom_specialization_skills.specialization_id, custom_specialization_skills.com_skill,
                                s.candidate_id
                            FROM
                            specialization s
                            INNER JOIN
                                (
                                    SELECT STRING_AGG(skill_name, :separator ORDER BY skill_name) AS com_skill,
                                        specialization_id 
                                    FROM specialization_skills
                                    GROUP BY specialization_id
                                ) AS custom_specialization_skills
                                ON custom_specialization_skills.specialization_id=s.id
                        )
                        SELECT com_skill, candidate_id
                        FROM custom
                        GROUP BY com_skill, candidate_id
                    )
                    SELECT COUNT(*), com_skill
                    FROM custom_two
                    GROUP BY com_skill
                    ORDER BY COUNT(*) DESC;
                    """,
                    dict(separator=skill_separator)
                ))
                # helper function to get list of unique skills
                skills_unique: list = self.get_unique_skills(specialization_skills_count)
                skills_trend = fetch_skill_trends(skills_unique, ds_services)
                # helper function to get dict of specializations(with name, skill set & candidate count)
                self.get_list_of_specialization(response_dict, specialization_skills_count, skills_trend)
            else:  # OR: if skill_set:
                # sorting is essential. After skill get sorted, it does not matter whether specialization has a skill set of java,python or python,java
                specialization_skills_sorted_str = skill_separator.join(tuple(sorted(skill_set)))
                if specialization_skills_sorted_str:
                    response_dict['candidate_results'] = {}
                    specialization_cand_ids = list(uow.session.execute(
                        """
                        WITH custom AS(
                            SELECT custom_specialization_skills.specialization_id, custom_specialization_skills.com_skill,
                                s.candidate_id
                            FROM
                            specialization s
                            INNER JOIN
                                (
                                    SELECT STRING_AGG(skill_name, :separator ORDER BY skill_name) AS com_skill,
                                        specialization_id 
                                    FROM specialization_skills
                                    GROUP BY specialization_id
                                ) AS custom_specialization_skills
                                ON custom_specialization_skills.specialization_id=s.id
                        )
                        SELECT candidate_id 
                        FROM custom
                        GROUP BY com_skill, candidate_id
                        HAVING com_skill = :specialization_skills_sorted_str;
                        """,
                        dict(specialization_skills_sorted_str=specialization_skills_sorted_str,
                             separator=skill_separator)
                    ))
                    specialization_cand_ids = tuple(__each[0] for __each in specialization_cand_ids)
                    if specialization_cand_ids:
                        candidates_info = list(uow.session.execute(
                            """
                            SELECT c.candidate_id, c.first_name, c.last_name, c.email, c.title, c.picture_url, 
                                l.city, l.country, l.state,
                                p.project_id, p.project_name, 
                                r.role_name 
                            FROM candidate c 
                            LEFT JOIN location l ON c.location_id=l.id
                            LEFT JOIN role r ON r.id::text=c.role_id::text
                            LEFT JOIN (
                                  SELECT candidate_id, project_name, project_id, assignment_start_date, 
                                      assignment_end_date, 
                                      ROW_NUMBER() OVER (PARTITION BY candidate_id 
                                                        ORDER BY assignment_start_date DESC, assignment_end_date DESC
                                                        ) row_number
                                  FROM project_candidate 
                            ) AS p ON p.candidate_id=c.candidate_id
                            WHERE c.candidate_id in :specialization_cand_ids AND p.row_number = 1;
                            """,
                            dict(specialization_cand_ids=specialization_cand_ids)
                        ))
                        if candidates_info:
                            # helper function to get all information of list if candidates
                            candidate_results: dict = self.get_candidate_info(candidates_info, minio_obj)
                            response_dict['candidate_results'].update(candidate_results)
            return response_dict
