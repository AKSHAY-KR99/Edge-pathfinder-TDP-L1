from datetime import date

from app import app
from flask_restful import reqparse
import pandas as pd
from service_layer.uow.abstract_uow.pathfinder_uow import PathfinderUoW
from service_layer.controllers.tenant_access_controller import TenantAccessController
from typing import List


class EntityService:
    """
    EntityService is used to fetch data from database.
    All method of this service are static methods.
    """

    @staticmethod
    def get_all_skill_names_by_candidate_id(candidate_id: str, uow: PathfinderUoW) -> List[str]:
        """
        It will fetch all skill_name from skill table by candidate_id. All skill names are in lower case.

        Parameters:
            candidate_id (str): candidate id.
            uow (PathfinderUoW): Pathfinder sql uow.
        Returns:
            list of skill name.
        Examples:
            ["java", "python"]
        Raises:
            None
        """
        skills = []
        with uow:
            fetch_candidate_skills = list(uow.session.execute(
                "SELECT TRIM(LOWER(name)) as name FROM skill WHERE candidate_id = :candidate_id",
                dict(candidate_id=candidate_id)
            ))
            if fetch_candidate_skills:
                df = pd.DataFrame(fetch_candidate_skills, columns=["name"])
                skills = list(df.name.values)
        return skills

    @staticmethod
    def get_account_by_account_id_code(account_id_code: str, uow: PathfinderUoW):
        """
        Fetch account details by account_id code.

        Parameters:
            account_id_code (str): Account Id code.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Account
        Examples:
            {account_id: str, account_name: str}
        Raises:
            None
        """
        account = None
        with uow:
            if account_id_code is not None and account_id_code.strip() != "":
                account = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS account_id, account_name FROM account 
                    WHERE account_id = :account_id""", dict(account_id=account_id_code)
                ).first()
        return account

    @staticmethod
    def get_account_by_id(id: str, uow: PathfinderUoW):
        """
        Fetch account details by id.

        Parameters:
            id (str): Account Id .
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Account
        Examples:
            {account_id: str, account_name: str}
        Raises:
            None
        """
        account = None
        with uow:
            if id is not None and id.strip() != "":
                account = uow.session.execute(
                    """SELECT account_id, account_name FROM account 
                    WHERE id = :id""", dict(id=id)
                ).first()
        return account

    @staticmethod
    def get_applications_applied_by_candidate_id(candidate_id: str, uow: PathfinderUoW):
        """
        Fetch applied applications by candidate_id.

        Parameters:
            candidate_id (str): Candidate Id .
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of application
        Examples:
            [{job_id: str}]
        Raises:
            None
        """
        application = []
        with uow:
            if app.config['APP_MODE'] != 'dev':
                applied_application_status = app.config['ETC'].get(reqparse.request.headers.get('TENANT-ID'),{}).get\
                    ('applied_application_status',['applied'])
            else:
                applied_application_status = eval(app.config['ETC'].get(reqparse.request.headers.get('TENANT-ID'), '{}')).get\
                    ('applied_application_status', ['applied'])
            if candidate_id is not None and candidate_id.strip() != "":
                application = list(uow.session.execute(
                    """SELECT job_id FROM applications WHERE application_status IN :applied_application_status AND 
                    candidate_id = :candidate_id""", dict(candidate_id=candidate_id,
                                                          applied_application_status=tuple(applied_application_status))
                ))
        return application

    @staticmethod
    def get_application_custom_by_candidate_id(candidate_id: str, app_status: str, uow: PathfinderUoW):
        """
        Fetch custom applications by candidate_id and application status.

        Parameters:
            candidate_id (str): Candidate Id .
            app_status (str): Application Status.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of custom application
        Examples:
            [{job_id: str}]
        Raises:
            None
        """
        application = []
        with uow:
            if candidate_id is not None and candidate_id.strip() != "" and \
                    app_status is not None and app_status.strip() != "":
                application = list(uow.session.execute(
                    """SELECT job_id FROM candidate_application_custom WHERE application_status = :app_status AND 
                    candidate_id = :candidate_id""", dict(candidate_id=candidate_id, app_status=app_status)
                ))
        return application

    @staticmethod
    def get_tenant_specific_closed_jobs(tenant_access_control: TenantAccessController, uow: PathfinderUoW):
        """
        Fetch the closed demands which should be excluded from the list
        of jobs that a candidate can apply

        Parameters:
            tenant_access_control(TenantAccessController): Tenant access control
            uow (PathfinderUoW): Pathfinder sql uow

        Returns:
            List of jobs which are already closed or filled
        Examples:
            [{job_id: str}]
        Raises:
            None
        """
        valid_job_statuses = tenant_access_control.get_valid_job_status_param()
        closed_job_list = []
        if valid_job_statuses:
            with uow:
                closed_job_list = list(uow.session.execute(
                    "SELECT job_id FROM job WHERE lower(demand_status) not in ('{demand_statuses}')".
                    format(demand_statuses=','.join(valid_job_statuses))
                ))
        return closed_job_list

    @staticmethod
    def get_application_count_by_job_id(job_id: str, uow: PathfinderUoW):
        """
        Fetch application count details by job id.

        Parameters:
            job_id (str): Job Id .
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of application
        Examples:
            {applicants_count: int}
        Raises:
            None
        """
        application = None
        with uow:
            if job_id is not None and job_id.strip() != "":
                application = uow.session.execute(
                    """SELECT count(job_id) AS applicants_count FROM applications 
                    WHERE job_id = :job_id""", dict(job_id=job_id)
                ).first()
        return application

    @staticmethod
    def get_application_count_by_job_id_bulk(job_ids: set, uow: PathfinderUoW):
        """
        Fetch application counts details by job ids.
        Parameters:
            job_ids (list): Job Ids .
            uow (PathfinderUoW): Pathfinder sql uow.
        Returns:
            Results of applications
        Raises:
            None
        """
        applications_data = {}
        with uow:
            if job_ids is not None and len(job_ids) != 0:
                if len(job_ids) == 1:
                    query = "SELECT job_id, count(job_id) AS applicants_count FROM applications WHERE job_id = '{}' GROUP BY job_id".format(
                        list(job_ids)[0]
                    )
                else:
                    query = "SELECT job_id, count(job_id) AS applicants_count FROM applications WHERE job_id IN {} GROUP BY job_id".format(
                        tuple(job_ids)
                    )
                applications = uow.session.execute(query)
                for application in applications:
                    applications_data[application.job_id] = {
                        "applicants_count": application.applicants_count
                    }
        return applications_data

    @staticmethod
    def get_bookmark_by_candidate_id(candidate_id: str, uow: PathfinderUoW):
        """
        Fetch bookmark by candidate id.

        Parameters:
            candidate_id (str): Job Id .
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of bookmarks
        Examples:
            [{bookmark_id: str, job_id: str}]
        Raises:
            None
        """
        bookmarks = []
        with uow:
            if candidate_id is not None and candidate_id.strip() != "":
                bookmarks = list(uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS bookmark_id, job_id FROM bookmark 
                    WHERE candidate_id = :candidate_id""", dict(candidate_id=candidate_id)
                ))
        return bookmarks

    @staticmethod
    def get_business_unit_by_short_name(short_name: str, uow: PathfinderUoW):
        """
        Fetch Business Unit by short_name.

        Parameters:
            short_name (str): Short Name.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Business Unit.
        Examples:
            {bu_id: str, name: str, description: str, status: str, primary_parent_id: str, primary_location_id: str}
        Raises:
            None
        """
        business_unit = None
        with uow:
            if short_name is not None and short_name.strip() != "":
                business_unit = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS bu_id, name, description, status,
                    CAST(primary_parent AS VARCHAR) AS primary_parent_id, 
                    CAST(primary_location AS VARCHAR) AS primary_location_id
                    FROM business_unit WHERE short_name = :short_name""", dict(short_name=short_name)
                ).first()
        return business_unit

    @staticmethod
    def get_business_unit_by_id(id: str, uow: PathfinderUoW):
        """
        Fetch Business Unit by id.

        Parameters:
            id (str): Id.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Business Unit.
        Examples:
            {name: str, short_name: str, description: str, status: str, primary_parent_id: str, primary_location_id: str}
        Raises:
            None
        """
        business_unit = None
        with uow:
            if id is not None and id.strip() != "":
                business_unit = uow.session.execute(
                    """SELECT name, short_name, description, status,
                    CAST(primary_parent AS VARCHAR) AS primary_parent_id, 
                    CAST(primary_location AS VARCHAR) AS primary_location_id
                    FROM business_unit WHERE id = :id""", dict(id=id)
                ).first()
        return business_unit

    @staticmethod
    def get_candidate_count_by_candidate_id(candidate_id, uow: PathfinderUoW):
        """
        Fetch total candidate count by candidate_id.

        Parameters:
            candidate_id (str): Candidate Id.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Candidate.
        Examples:
            {cand_count: int}
        Raises:
            None
        """
        check_candidate = None
        with uow:
            check_candidate = uow.session.execute(
                "SELECT count(*) as cand_count FROM candidate WHERE candidate_id = :candidate_id",
                dict(candidate_id=candidate_id)
            ).first()
        return check_candidate

    @staticmethod
    def get_candidate_data_by_candidate_id(candidate_id, uow: PathfinderUoW):
        """
        Fetch Candidate details by candidate_id.

        Parameters:
            candidate_id (str): Candidate Id.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Candidate.
        Examples:
            {candidate_id: str, first_name: str, last_name: str, email: str, title: str, date_of_joining: str
            function: str, subsidiary_id: str, role_id: str, location_id: str, picture_url: str, resume_url: str,
            linkedin: str, stackoverflow: str, grade_id: str, sub_grade_id: str, github: str, new_user: bool,
            resume_ext: str, total_exp: int, applying_jobs: bool, employment_type: str, walkthrough_required: bool,
            line_manager_id: str}
        Raises:
            None
        """
        candidate = None
        with uow:
            if candidate_id is not None and candidate_id.strip() != "":
                candidate = uow.session.execute(
                    """SELECT candidate_id,  first_name, last_name, email, title, function, 
                    to_char(date_of_joining, 'YYYY-MM-DD') AS date_of_joining,
                    CAST(role_id as VARCHAR) AS role_id, 
                    CAST(location_id as VARCHAR) AS location_id,  
                    CAST(grade_id as VARCHAR) AS grade_id, 
                    CAST(sub_grade_id as VARCHAR) AS sub_grade_id, 
                    picture_url, resume_url, linkedin, twitter, stackoverflow, subsidiary_id,
                    github, new_user, resume_ext, total_exp, applying_jobs, 
                    employment_type, walkthrough_required, line_manager_id, resume_size, resume_uploaded_name, resume_uploaded_date
                    FROM candidate WHERE candidate_id = :candidate_id
                    """, dict(candidate_id=candidate_id)
                ).first()

        candidate_exists = True if candidate else False
        return candidate_exists, candidate

    @staticmethod
    def get_cand_id_using_unique_ident(table_name: str, column_name: str, unique_identifier: str,
                                       uow: PathfinderUoW):
        """
        Get the candidate id based on the unique identifier
        """
        candidate_id = None
        with uow:
            if unique_identifier is not None and unique_identifier.strip() != "":
                candidate_id = uow.session.execute(
                    """SELECT candidate_id 
                    FROM """+table_name+""" WHERE """+column_name+"""= :unique_identifier""",
                    dict(unique_identifier=unique_identifier)
                ).first()
        return candidate_id

    @staticmethod
    def get_certificate_by_candidate_id(candidate_id: str, uow: PathfinderUoW):
        """
        Fetch all certificate of a candidate by candidate_id.

        Parameters:
            candidate_id (str): Candidate id.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Certificate.
        Examples:
            {id: str, title: str, certificate_id: str, skills: List[str], certificate_url: str, image_url: str,
            valid_from: str, valid_to: str, issued_by: str, expires: bool, file_name: str}
        Raises:
            None
        """
        certificates = []
        with uow:
            if candidate_id is not None and candidate_id.strip() != "":
                certificates = list(uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS id, title, certificate_id, skills, 
                    certificate_url, candidate_id, image_url, issued_by, expires, file_name,
                    to_char(valid_from, 'YYYY-MM-DD') AS valid_from, 
                    to_char(valid_to, 'YYYY-MM-DD') AS valid_to 
                    FROM certificate WHERE candidate_id = :candidate_id""",
                    dict(candidate_id=candidate_id)
                ))
        return certificates

    @staticmethod
    def get_domain_by_domain_id_code(domain_id_code: str, uow: PathfinderUoW):
        """
        Fetch Domain by domain_id code.

        Parameters:
            domain_id_code (str): Domain id code.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Domain.
        Examples:
            {domain_id: str, domain_name: str}
        Raises:
            None
        """
        domain = None
        with uow:
            if domain_id_code is not None and domain_id_code.strip() != "":
                domain = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS domain_id, domain_name
                    FROM domain WHERE domain_id = :domain_id""", dict(domain_id=domain_id_code)
                ).first()
        return domain

    @staticmethod
    def get_domain_by_id(id: str, uow: PathfinderUoW):
        """
        Fetch Domain by id.

        Parameters:
            id (str): Id.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Domain.
        Examples:
            {domain_id: str, domain_name: str}
        Raises:
            None
        """
        domain = None
        with uow:
            if id is not None and id.strip() != "":
                domain = uow.session.execute(
                    """SELECT domain_id, domain_name
                    FROM domain WHERE id = :id""", dict(id=id)
                ).first()
        return domain

    @staticmethod
    def get_education_by_candidate_id(candidate_id: str, uow: PathfinderUoW):
        """
        Fetch all education of a candidate by candidate_id.

        Parameters:
            candidate_id (str): Candidate id.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Education.
        Examples:
            {education_id: str, institute: str, course: str,  start_date: str,
            end_date: str, location_id: str, score: str, studying: bool}
        Raises:
            None
        """
        educations = []
        with uow:
            if candidate_id is not None and candidate_id.strip() != "":
                educations = list(uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS education_id, institute, course, 
                    to_char(start_date, 'YYYY-MM-DD') AS start_date,
                    to_char(end_date, 'YYYY-MM-DD') AS end_date, 
                    CAST(location_id AS VARCHAR) AS location_id, score, studying
                    FROM education WHERE candidate_id = :candidate_id""",
                    dict(candidate_id=candidate_id)
                ))
        return educations

    @staticmethod
    def get_express_interest_by_candidate_id(candidate_id: str, uow: PathfinderUoW):
        """
        Fetch express interest by candidate id.

        Parameters:
            candidate_id (str): Job Id .
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of interested jobs.
        Examples:
            [{id: str, job_id: str}]
        Raises:
            None
        """
        interested_jobs = []
        with uow:
            if candidate_id is not None and candidate_id.strip() != "":
                interested_jobs = list(uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS id, job_id, applied_on FROM express_interest
                    WHERE candidate_id = :candidate_id""", dict(candidate_id=candidate_id)
                ))
        return interested_jobs

    @staticmethod
    def get_function_by_short_name(short_name: str, uow: PathfinderUoW):
        """
        Fetch function details by function short_name.

        Parameters:
            short_name (str): Function short_name.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Function.s
        Examples:
            {function_id: str, function_name: str, description: str, function_status: str}
        Raises:
            None
        """
        function = None
        with uow:
            if short_name is not None and short_name.strip() != "":
                function = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS function_id, function_name, description, function_status
                    FROM function WHERE short_name = :short_name""", dict(short_name=short_name)
                ).first()
        return function

    @staticmethod
    def get_function_by_function_name(function_name: str, uow: PathfinderUoW):
        function = None
        with uow:
            if function_name is not None and function_name.strip() != "":
                function = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS function_id, function_name, description, function_status
                    FROM function WHERE function_name = :function_name""", dict(function_name=function_name)
                ).first()
        return function

    @staticmethod
    def get_function_by_id(id: str, uow: PathfinderUoW):
        """
        Fetch function details by id.

        Parameters:
            id (str): Function id.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Function
        Examples:
            {id: str, function_name: str, short_name: str, description: str, function_status: str}
        Raises:
            None
        """
        function = None
        with uow:
            if id is not None and id.strip() != "":
                function = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS id, function_name, short_name, description, 
                    function_status FROM function WHERE id = :id""", dict(id=id)
                ).first()
        return function

    @staticmethod
    def get_department_by_name(name: str, uow: PathfinderUoW):
        department = None
        with uow:
            if name is not None and name.strip() != "":
                department = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS department_id, name, short_name,  description, status
                    FROM department WHERE name = :name""", dict(name=name)
                ).first()
        return department

    @staticmethod
    def get_grade_by_grade_code(grade_code: str, uow: PathfinderUoW):
        """
        Fetch grade details by grade_code.

        Parameters:
            grade_code (str): Grade code of a grade.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of grade
        Examples:
            {grade_id: str, grade_code: str, grade_description: str, level: int, exp_min: int, exp_max: int}
        Raises:
            None
        """
        grade = None
        with uow:
            if grade_code is not None and grade_code.strip() != "":
                grade = uow.session.execute(
                    """SELECT CAST(id as VARCHAR) AS grade_id, grade_code, grade_description, level, exp_min, 
                    exp_max FROM grade WHERE grade_code = :grade_code""", dict(grade_code=grade_code)
                ).first()
        return grade

    @staticmethod
    def get_grade_by_id(id: str, uow: PathfinderUoW):
        """
        Fetch grade details by id.
        Parameters:
            id (str): Id of grade.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of grade
        Examples:
            {grade_id: str, grade_code: str, grade_description: str, level: int, exp_min: int, exp_max: int}
        Raises:
            None
        """
        grade = None
        with uow:
            if id is not None and id.strip() != "":
                grade = uow.session.execute(
                    """SELECT CAST(id as VARCHAR) AS grade_id, grade_code, grade_description, level, 
                    exp_min, exp_max FROM grade WHERE id = :id""", dict(id=id)
                ).first()
        return grade

    @staticmethod
    def get_job_by_code(job_code: str, uow: PathfinderUoW):
        job = None
        with uow:
            if job_code is not None and job_code.strip() != "":
                job = uow.session.execute(
                    """
                    SELECT CAST(id AS VARCHAR) AS id, demand_status, title, job_description,
                    to_char(start_date, 'YYYY-MM-DD') AS start_date, 
                    to_char(end_date, 'YYYY-MM-DD') AS end_date, 
                    to_char(apply_by, 'YYYY-MM-DD') AS apply_by, 
                    to_char(posted_date, 'YYYY-MM-DD') AS posted_date, 
                    CAST(location_id AS VARCHAR) AS location_id, CAST(account_id AS VARCHAR) AS account_id,
                    CAST(project_id AS VARCHAR) AS project_id, CAST(grade_id AS VARCHAR) AS grade_id,
                    CAST(domain_id AS VARCHAR) AS domain_id, CAST(practice_id AS VARCHAR) AS practice_id,
                    CAST(function_id AS VARCHAR) AS function_id, CAST(bu_id AS VARCHAR) AS bu_id,
                    CAST(role_id AS VARCHAR) AS role_id, CAST(department_id AS VARCHAR) AS department_id,
                    CAST(sub_grade_id AS VARCHAR) AS sub_grade_id,
                    resource_manager_id, hiring_manager_id, open_positions, education_qualification,
                    experience_upper, experience_lower, shift, external_job_code, hot_job, 
                    to_char(position_start_date, 'YYYY-MM-DD') AS position_start_date, 
                    primary_skills, secondary_skills FROM job WHERE job_id = :job_code""", dict(job_code=job_code)
                ).first()
        return job

    @staticmethod
    def get_job_by_id(_id: str, uow: PathfinderUoW):
        job = None
        with uow:
            if _id is not None and _id.strip() != "":
                job = uow.session.execute(
                    """
                    SELECT job_id, demand_status, title, job_description,
                    to_char(start_date, 'YYYY-MM-DD') AS start_date, 
                    to_char(end_date, 'YYYY-MM-DD') AS end_date, 
                    to_char(apply_by, 'YYYY-MM-DD') AS apply_by, 
                    to_char(posted_date, 'YYYY-MM-DD') AS posted_date, 
                    CAST(location_id AS VARCHAR) AS location_id, CAST(account_id AS VARCHAR) AS account_id,
                    CAST(project_id AS VARCHAR) AS project_id, CAST(grade_id AS VARCHAR) AS grade_id,
                    CAST(domain_id AS VARCHAR) AS domain_id, CAST(practice_id AS VARCHAR) AS practice_id,
                    CAST(function_id AS VARCHAR) AS function_id, CAST(bu_id AS VARCHAR) AS bu_id,
                    CAST(role_id AS VARCHAR) AS role_id, CAST(department_id AS VARCHAR) AS department_id,
                    CAST(sub_grade_id AS VARCHAR) AS sub_grade_id,
                    resource_manager_id, hiring_manager_id, open_positions, education_qualification,
                    experience_upper, experience_lower, shift, external_job_code, hot_job, 
                    to_char(position_start_date, 'YYYY-MM-DD') AS position_start_date, 
                    primary_skills, secondary_skills FROM job WHERE id = :job_id""", dict(job_id=_id)
                ).first()
        return job

    @staticmethod
    def get_job_project_by_project_id_code(project_id_code: str, uow: PathfinderUoW):
        """
        It will fetch Project details by project_id code.

        Parameters
            project_id_code (str): project_id code
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Project
        Examples:
            {id: str, name: str, short_name: str, project_id: str, status: str,
            cost_center: str, effective_date: str, start_date: str, end_date: str,
            description: str, account_id: str, subsidiary_id: str, skills: List[str]}
        Raises:
            None
        """
        project = None
        with uow:
            if project_id_code is not None and project_id_code.strip() != "":
                project = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS id, name, short_name, project_id, status, cost_center,
                    to_char(effective_date, 'YYYY-MM-DD') AS effective_date, 
                    to_char(start_date, 'YYYY-MM-DD') AS start_date, 
                    to_char(end_date, 'YYYY-MM-DD') AS end_date, 
                    description, CAST(account_id AS VARCHAR) AS account_id, 
                    CAST(subsidiary_id AS VARCHAR) AS subsidiary_id, skills
                    FROM project_job WHERE project_id = :project_id""", dict(project_id=project_id_code)
                ).first()
        return project

    @staticmethod
    def get_job_family_by_job_family_id_code(job_family_id_code: str, uow: PathfinderUoW):
        """
        Fetch Job Family details by job_family_id code.

        Parameters:
            job_family_id_code (str): Job family id code.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Job Family.
        Examples:
            {job_family_id: str, job_family_name: str}
        Raises:
            None
        """
        function = None
        with uow:
            if job_family_id_code is not None and job_family_id_code.strip() != "":
                function = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS job_family_id, job_family_name
                    FROM job_family WHERE job_family_id = :job_family_id""", dict(job_family_id=job_family_id_code)
                ).first()
        return function

    @staticmethod
    def get_job_feedback_by_candidate_id(candidate_id: str, uow: PathfinderUoW):
        """
        Fetch Job feedback details by job_id and candidate_id.

        Parameters:
            candidate_id (str): Candidate id.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Job feedback.
        Examples:
            {job_id: str, id: str, preferred: bool, rating: int, relevant: str, reason: str}
        Raises:
            None
        """
        job_feedbacks = []
        with uow:
            job_feedbacks = list(uow.session.execute(
                """SELECT distinct(job_id) as job_id, CAST(id AS VARCHAR) AS id, preferred, rating, relevant, reason FROM job_feedback
                WHERE candidate_id = :candidate_id""",
                dict(candidate_id=candidate_id)
            ))
        return job_feedbacks

    @staticmethod
    def get_job_feedback_by_job_id_candidate_id(job_id: str, candidate_id: str, uow: PathfinderUoW):
        """
        Fetch Job feedback details by job_id and candidate_id.

        Parameters:
            job_id (str): Job id.
            candidate_id (str): Candidate id.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Job feedback.
        Examples:
            {id: str, preferred: bool, rating: int, relevant: str, reason: str}
        Raises:
            None
        """
        job_feedback = None
        with uow:
            if job_id is not None and job_id.strip() != "":
                job_feedback = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS id, preferred, rating, relevant, reason FROM job_feedback 
                    WHERE job_id = :job_id AND candidate_id = :candidate_id""",
                    dict(job_id=job_id, candidate_id=candidate_id)
                ).first()
        return job_feedback

    @staticmethod
    def get_location_by_city_country(city: str, country: str, uow: PathfinderUoW):
        """
        It will get location_id by city and country. If country is None then it will fetch by city.
        If city is None too then it will return None.

        Parameters:
            city (str): City Name.
            country (str): Country Name
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of location
        Examples:
            {location_id: str}
        Raises:
            None
        """
        location = None
        with uow:
            if country is not None and country.strip() != "" and city is not None and city.strip() != "":
                location = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS location_id FROM location 
                    WHERE LOWER(city) = :city AND LOWER(country) = :country""",
                    dict(city=city.lower(), country=country.lower())
                ).first()
            elif city is not None and city.strip() != "":
                location = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS location_id FROM location 
                    WHERE LOWER(city) = :city """,  dict(city=city.lower())
                ).first()
        return location

    @staticmethod
    def get_location_by_id(id: str, uow: PathfinderUoW):
        """
        Fetch location details by id.
        Parameters:
            id (str): Id of location.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of location
        Examples:
            {id: str, city: str, country: str, state: str, post_code: str, time_zone: str, campus: str}
        Raises:
            None
        """
        location = None
        with uow:
            if id is not None and id.strip() != "":
                location = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS id, city, country, state,  
                    post_code, time_zone, campus FROM location WHERE id = :id""", dict(id=id)
                ).first()
        return location

    @staticmethod
    def get_practice_by_id(id: str, uow: PathfinderUoW):
        """
        Fetch practice details by id.
        Parameters:
            id (str): Id of location.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of practice
        Examples:
            {practice_id: str, practice_name: str}
        Raises:
            None
        """
        practice = None
        with uow:
            if id is not None and id.strip() != "":
                practice = uow.session.execute(
                    """SELECT practice_id, practice_name FROM practice WHERE id = :id""", dict(id=id)
                ).first()
        return practice

    @staticmethod
    def get_practice_by_practice_id(practice_id: str, uow: PathfinderUoW):
        practice = None
        with uow:
            if practice_id is not None and practice_id.strip() != "":
                practice = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS id, practice_name FROM practice WHERE practice_id = :practice_id""",
                    dict(practice_id=practice_id)
                ).first()
        return practice

    @staticmethod
    def get_preferences_by_candidate_id(candidate_id: str, uow: PathfinderUoW):
        """
        Fetch preferences by candidate id.

        Parameters:
            candidate_id (str): Job Id .
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of preference.
        Examples:
            {preferences_id: str}
        Raises:
            None
        """
        preference = []
        with uow:
            if candidate_id is not None and candidate_id.strip() != "":
                preference = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS preferences_id FROM preferences 
                    WHERE candidate_id = :candidate_id""", dict(candidate_id=candidate_id)
                ).first()
        return preference

    @staticmethod
    def get_account_preferences_by_preferences_id(preferences_id: str, uow: PathfinderUoW):
        """
        Fetch account preferences by preferences_id.

        Parameters:
            preferences_id (str): preferences_id .
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of account preferences.
        Examples:
            [{account_id: str}]
        Raises:
            None
        """
        account_preferences = []
        with uow:
            if preferences_id is not None and preferences_id.strip() != "":
                account_preferences = list(uow.session.execute(
                    """SELECT CAST(account_id AS VARCHAR) AS account_id FROM account_preferences 
                    WHERE preferences_id = :preferences_id""", dict(preferences_id=preferences_id)
                ))
        return account_preferences

    @staticmethod
    def get_grade_preferences_by_preferences_id(preferences_id: str, uow: PathfinderUoW):
        """
        Fetch grade preferences by preferences_id.

        Parameters:
            preferences_id (str): preferences_id .
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of grade preferences.
        Examples:
            [{grade_id: str}]
        Raises:
            None
        """
        grade_preferences = []
        with uow:
            if preferences_id is not None and preferences_id.strip() != "":
                grade_preferences = list(uow.session.execute(
                    """SELECT CAST(grade_id AS VARCHAR) AS grade_id FROM grade_preferences 
                    WHERE preferences_id = :preferences_id""", dict(preferences_id=preferences_id)
                ))
        return grade_preferences

    @staticmethod
    def get_location_preferences_by_preferences_id(preferences_id: str, uow: PathfinderUoW):
        """
        Fetch location preferences by preferences_id.

        Parameters:
            preferences_id (str): preferences_id .
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of location preferences.
        Examples:
            [{location_id: str}]
        Raises:
            None
        """
        location_preferences = []
        with uow:
            if preferences_id is not None and preferences_id.strip() != "":
                location_preferences = list(uow.session.execute(
                    """SELECT CAST(location_id AS VARCHAR) AS location_id FROM location_preferences
                    WHERE preferences_id = :preferences_id""", dict(preferences_id=preferences_id)
                ))
        return location_preferences

    @staticmethod
    def get_manager_preferences_by_preferences_id(preferences_id: str, uow: PathfinderUoW):
        """
        Fetch manager preferences by preferences_id.

        Parameters:
            preferences_id (str): preferences_id .
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of manager preferences.
        Examples:
            [{manager_id: str}]
        Raises:
            None
        """
        manager_preferences = []
        with uow:
            if preferences_id is not None and preferences_id.strip() != "":
                manager_preferences = list(uow.session.execute(
                    """SELECT CAST(manager_id AS VARCHAR) AS manager_id FROM manager_preferences
                    WHERE preferences_id = :preferences_id""", dict(preferences_id=preferences_id)
                ))
        return manager_preferences

    @staticmethod
    def get_role_preferences_by_preferences_id(preferences_id: str, uow: PathfinderUoW):
        """
        Fetch role preferences by preferences_id.

        Parameters:
            preferences_id (str): preferences_id .
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of role preferences.
        Examples:
            [{role_id: str}]
        Raises:
            None
        """
        role_preferences = []
        with uow:
            if preferences_id is not None and preferences_id.strip() != "":
                role_preferences = list(uow.session.execute(
                    """SELECT CAST(role_id AS VARCHAR) AS role_id FROM role_preferences 
                    WHERE preferences_id = :preferences_id""", dict(preferences_id=preferences_id)
                ))
        return role_preferences

    @staticmethod
    def get_skill_preferences_by_preferences_id(preferences_id: str, uow: PathfinderUoW):
        """
        Fetch skill preferences by preferences_id.

        Parameters:
            preferences_id (str): preferences_id .
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of skill preferences.
        Examples:
            [{skill_name: str}]
        Raises:
            None
        """
        skill_preferences = []
        with uow:
            if preferences_id is not None and preferences_id.strip() != "":
                skill_preferences = list(uow.session.execute(
                    """SELECT skill_name FROM skill_preferences
                    WHERE preferences_id = :preferences_id""", dict(preferences_id=preferences_id)
                ))
        return skill_preferences

    @staticmethod
    def get_title_preferences_by_preferences_id(preferences_id: str, uow: PathfinderUoW):
        """
        Fetch title preferences by preferences_id.

        Parameters:
            preferences_id (str): preferences_id .
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of title preferences.
        Examples:
            [{title_preferences: str}]
        Raises:
            None
        """
        title_preferences = []
        with uow:
            if preferences_id is not None and preferences_id.strip() != "":
                title_preferences = list(uow.session.execute(
                    """SELECT title FROM title_preferences
                    WHERE preferences_id = :preferences_id""", dict(preferences_id=preferences_id)
                ))
        return title_preferences

    @staticmethod
    def get_role_by_candidate_id(candidate_id: str, uow: PathfinderUoW):
        """
        It will fetch role_name and candidate title from table candidate and role table.

        Parameters:
            candidate_id (str): candidate id.
            uow (PathfinderUoW): Pathfinder sql uow.
        Returns:
            Results of candidate.
        Examples:
            {role: str, title: str}
        Raises:
            None
        """
        with uow:
            return uow.session.execute(
                """
                SELECT r.role_name as role, c.title FROM candidate c
                INNER JOIN role r ON CAST(c.role_id AS UUID) = r.id WHERE
                candidate_id = :candidate_id""", dict(candidate_id=candidate_id)
            ).first()

    @staticmethod
    def get_role_by_role_id_code(role_id_code: str, uow: PathfinderUoW):
        """
        Fetch Role by role_id code.

        Parameters:
            role_id_code (str): Role Id Code.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Role
        Examples:
            {role_id: str, role_name: str, job_family_id: str, sub_job_family_id: str,
            grade_id: str, sub_grade_id: str, career_stream_id: str, job_titles: str, role_description: str}
        Raises:
            None
        """
        role = None
        with uow:
            if role_id_code is not None and role_id_code.strip() != "":
                role = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS role_id, role_name, 
                    CAST(job_family_id AS VARCHAR) AS job_family_id, 
                    CAST(sub_job_family_id AS VARCHAR) AS sub_job_family_id, 
                    CAST(grade_id AS VARCHAR) AS grade_id,
                    CAST(sub_grade_id AS VARCHAR) AS sub_grade_id, 
                    CAST(career_stream_id AS VARCHAR) AS career_stream_id,
                    job_titles, role_description 
                    FROM role WHERE role_id = :role_id""", dict(role_id=role_id_code)
                ).first()
        return role

    @staticmethod
    def get_role_by_id(id: str, uow: PathfinderUoW):
        """
        Fetch Role by id.

        Parameters:
            id (str): Id.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Role
        Examples:
            {role_id: str, role_name: str, job_family_id: str, sub_job_family_id: str,
            grade_id: str, sub_grade_id: str, career_stream_id: str, job_titles: str, role_description: str}
        Raises:
            None
        """
        role = None
        with uow:
            if id is not None and id.strip() != "":
                role = uow.session.execute(
                    """SELECT role_id, role_name, 
                    CAST(job_family_id AS VARCHAR) AS job_family_id, 
                    CAST(sub_job_family_id AS VARCHAR) AS sub_job_family_id, 
                    CAST(grade_id AS VARCHAR) AS grade_id,
                    CAST(sub_grade_id AS VARCHAR) AS sub_grade_id, 
                    CAST(career_stream_id AS VARCHAR) AS career_stream_id,
                    job_titles, role_description FROM role WHERE id = :id""", dict(id=id)
                ).first()
        return role

    @staticmethod
    def get_project_details_by_candidate_id(candidate_id: str, uow: PathfinderUoW):
        """
        Fetch all Project details of a candidate by candidate_id.

        Parameters:
            candidate_id (str): Candidate id.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Candidate Project details.
        Examples:
            {project_id: str, project_name: str, assignment_start_date: str, assignment_end_date: str, responsibilities: str,
            is_current_employee: bool, skills: str, allocation_percentage: int, cand_proj_id: str, is_company_project: bool }
        Raises:
            None
        """
        projects = None
        with uow:
            if candidate_id is not None and candidate_id.strip() != "":
                projects = uow.session.execute(
                    """SELECT project_name, project_id,
                      assignment_start_date, assignment_end_date,
                      responsibilities, is_current_employee, skills,
                      allocation_percentage, cand_proj_id, 
                      is_company_project from project_candidate where 
                      candidate_id = :candidate_id""", dict(candidate_id=candidate_id)
                )
        return projects

    @staticmethod
    def get_skill_by_candidate_id(candidate_id: str, uow: PathfinderUoW):
        """
        Fetch all Candidate Skill of a candidate by candidate_id.

        Parameters:
            candidate_id (str): Candidate id.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Candidate skill.
        Examples:
            {id: str, name: str, skill_type: str, proficiency: str, experience_in_years: int,
            experience_in_months: int, last_used_year: int, last_used_month: int}
        Raises:
            None
        """
        skills = []
        with uow:
            if candidate_id is not None and candidate_id.strip() != "":
                skills = list(uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS id, name, skill_type, proficiency,
                    experience_in_years, experience_in_months, last_used_year, last_used_month
                    FROM skill WHERE candidate_id = :candidate_id""", dict(candidate_id=candidate_id)
                ))
        return skills

    @staticmethod
    def get_skill_by_candidate_id_and_skill_name(candidate_id: str, skill_name: str, uow: PathfinderUoW):
        """
        Fetch Skill of a candidate by candidate_id and skill name.

        Parameters:
            candidate_id (str): Candidate id.
            skill_name (str): Skill name.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Result of Candidate skill by candidate id and name.
        Examples:
            {id: str, name: str, skill_type: str, proficiency: str, experience_in_years: int,
            experience_in_months: int, last_used_year: int, last_used_month: int}
        Raises:
            None
        """
        skill = None
        with uow:
            if candidate_id is not None and candidate_id.strip() != "":
                skill = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS id, name, skill_type, proficiency,
                    experience_in_years, experience_in_months, last_used_year, last_used_month
                    FROM skill WHERE candidate_id = :candidate_id and name = :skill_name """,
                    dict(candidate_id=candidate_id, skill_name=skill_name)
                ).first()
        return skill

    @staticmethod
    def get_sub_grade_by_sub_grade_code(sub_grade_code: str, uow: PathfinderUoW):
        """
        Fetch sub grade details by sub_grade_code.

        Parameters:
            sub_grade_code (str): Sub Grade Code
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Sub Grade
        Examples:
            {sub_grade_id: str, grade_id: str, sub_grade_code: str, sub_grade_description: str, level: int}
        Raises:
            None
        """
        sub_grade = None
        with uow:
            if sub_grade_code is not None and sub_grade_code.strip() != "":
                sub_grade = uow.session.execute(
                    """SELECT CAST(id as VARCHAR) AS sub_grade_id, CAST(grade_id as VARCHAR) AS grade_id, 
                    sub_grade_code, sub_grade_description, level FROM sub_grade 
                    WHERE sub_grade_code = :sub_grade_code""", dict(sub_grade_code=sub_grade_code)
                ).first()
        return sub_grade

    @staticmethod
    def get_sub_grade_by_id(id: str, uow: PathfinderUoW):
        """
        Fetch sub grade details by id.

        Parameters:
            id (str): Id of Sub Grade.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Sub Grade
        Examples:
            {sub_grade_id: str, grade_id: str, sub_grade_code: str, sub_grade_description: str, level: int}
        Raises:
            None
        """
        sub_grade = None
        with uow:
            if id is not None and id.strip() != "":
                sub_grade = uow.session.execute(
                    """SELECT CAST(id as VARCHAR) AS sub_grade_id, CAST(grade_id as VARCHAR) AS grade_id,
                     sub_grade_code, sub_grade_description, level FROM sub_grade WHERE id = :id""", dict(id=id)
                ).first()
        return sub_grade

    @staticmethod
    def get_visa_details_by_candidate_id(candidate_id: str, uow: PathfinderUoW):
        """
        Fetch all Visa Details of a candidate by candidate_id.

        Parameters:
            candidate_id (str): Candidate id.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Visa Details.
        Examples:
            {visa_detail_id: str, visa_type: str, country: str, valid_from: str, valid_till: str}
        Raises:
            None
        """
        visa_details = []
        with uow:
            if candidate_id is not None and candidate_id.strip() != "":
                visa_details = list(uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS visa_detail_id, visa_type, country, 
                    to_char(valid_from, 'YYYY-MM-DD') AS valid_from, 
                    to_char(valid_till, 'YYYY-MM-DD') AS valid_till
                    FROM visa_details WHERE candidate_id = :candidate_id""",
                    dict(candidate_id=candidate_id)
                ))
        return visa_details

    @staticmethod
    def get_work_experience_by_candidate_id(candidate_id: str, uow: PathfinderUoW):
        """
        Fetch all Work Experience of a candidate by candidate_id.

        Parameters:
            candidate_id (str): Candidate id.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Work Experience.
        Examples:
            {work_experience_id: str, title: str, start_date: str, end_date: str,
            company: str, employment_type: str, location_id: str,
            responsibilities: str, current_working_status: bool }
        Raises:
            None
        """
        work_exp = []
        with uow:
            if candidate_id is not None and candidate_id.strip() != "":
                work_exp = list(uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS work_experience_id, title, 
                    to_char(start_date, 'YYYY-MM-DD') AS start_date, 
                    to_char(end_date, 'YYYY-MM-DD') AS end_date, 
                    CAST(location AS VARCHAR) AS location_id, 
                    company, employment_type, responsibilities, current_working_status
                    FROM work_experience WHERE candidate_id = :candidate_id""",
                    dict(candidate_id=candidate_id)
                ))
        return work_exp

    @staticmethod
    def get_first_work_experience_by_candidate_id(candidate_id: str, uow: PathfinderUoW):
        """
        Fetch all Work Experience of a candidate by candidate_id.

        Parameters:
            candidate_id (str): Candidate id.
            uow (PathfinderUoW): Pathfinder sql uow.

        Returns:
            Results of Work Experience.
        Examples:
            {work_experience_id: str, title: str, start_date: str, end_date: str,
            company: str, employment_type: str, location_id: str,
            responsibilities: str, current_working_status: bool }
        Raises:
            None
        """
        work_exp = None
        with uow:
            if candidate_id is not None and candidate_id.strip() != "":
                work_exp = uow.session.execute(
                    """SELECT CAST(id AS VARCHAR) AS id, title, 
                    to_char(start_date, 'YYYY-MM-DD') AS start_date, 
                    to_char(end_date, 'YYYY-MM-DD') AS end_date, 
                    CAST(location AS VARCHAR) AS location_id, 
                    company, employment_type, responsibilities, current_working_status
                    FROM work_experience WHERE candidate_id = :candidate_id""",
                    dict(candidate_id=candidate_id)
                ).first()
        return work_exp

    @staticmethod
    def get_expired_jobs(uow: PathfinderUoW):
        """
           Fetch all expired jobs.

           Parameters:
               uow (PathfinderUoW): Pathfinder sql uow
           Returns:
               All expired jobs
       """
        with uow:
            all_jobs_list = list(uow.session.execute(
                "SELECT job_id, end_date FROM job"
            ))
            expired_job_list = []
            current_date = date.today()
            if all_jobs_list is not None:
                for job in all_jobs_list:
                    if current_date > job['end_date']:
                        expired_job_list.append(job['job_id'])
            return expired_job_list
