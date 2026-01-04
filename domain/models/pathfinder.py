# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import List
from domain.entities.job import Job
from domain.entities.candidate import Candidate
from domain.entities.applications import Applications
from domain.entities.role_preferences import RolePreferences
from domain.entities.grade_preferences import GradePreferences
from domain.entities.skill_preferences import SkillPreferences
from domain.entities.title_preferences import TitlePreferences
from domain.entities.account_preferences import AccountPreferences
from domain.entities.manager_preferences import ManagerPreferences
from domain.entities.function_preferences import FunctionPreferences
from domain.entities.location_preferences import LocationPreferences
from domain.events import pathfinder_events


class Pathfinder:

    def __init__(self):
        pass


class PathfinderCandidate(object):

    def __init__(
            self,
            pathfinder_candidate: Candidate
    ):
        self.candidate_id = pathfinder_candidate.candidate_id
        self.first_name = pathfinder_candidate.first_name
        self.last_name = pathfinder_candidate.last_name
        self.email = pathfinder_candidate.email
        self.title = pathfinder_candidate.title
        self.date_of_joining = pathfinder_candidate.date_of_joining
        self.subsidiary_id = pathfinder_candidate.subsidiary_id
        self.role_id = pathfinder_candidate.role_id
        self.location_id = pathfinder_candidate.location_id
        self.function = pathfinder_candidate.function
        self.line_manager_id = pathfinder_candidate.line_manager_id
        self.picture_url = pathfinder_candidate.picture_url
        self.resume_url = pathfinder_candidate.resume_url
        self.grade_id = pathfinder_candidate.grade_id
        self.sub_grade_id = pathfinder_candidate.sub_grade_id
        self.linkedin = pathfinder_candidate.linkedin
        self.twitter = pathfinder_candidate.twitter
        self.stackoverflow = pathfinder_candidate.stackoverflow
        self.github = pathfinder_candidate.github
        self.new_user = pathfinder_candidate.new_user
        self.resume_ext = pathfinder_candidate.resume_ext
        self.total_exp = pathfinder_candidate.total_exp
        self.applying_jobs = pathfinder_candidate.applying_jobs
        self.employment_type = pathfinder_candidate.employment_type
        self.walkthrough_required = pathfinder_candidate.walkthrough_required
        self.resume_size = pathfinder_candidate.resume_size
        self.resume_uploaded_name = pathfinder_candidate.resume_uploaded_name
        self.resume_uploaded_date = pathfinder_candidate.resume_uploaded_date
        self.tenant_id = None
        self.client_id = None
        self.events = []

    def create_user(self):
        return {
            "candidate_id": self.candidate_id,
            "email": self.email,
            "tenant_id": self.tenant_id,
            "client_id":  self.client_id
        }

    def update_user(self):
        return {
            "candidate_id": self.candidate_id,
            "email": self.email
        }

    def upsert_elastic(self):
        self.events.append(
            pathfinder_events.UpsertCandidateOnElastic(
                self.candidate_id,
                self.first_name,
                self.last_name,
                self.email,
                self.title,
                self.date_of_joining,
                self.subsidiary_id,
                self.role_id,
                self.location_id,
                self.function,
                self.line_manager_id,
                self.picture_url,
                self.resume_url,
                self.grade_id,
                self.sub_grade_id,
                self.linkedin,
                self.twitter,
                self.stackoverflow,
                self.github,
                self.new_user,
                self.resume_ext,
                self.total_exp,
                self.applying_jobs,
                self.employment_type,
                self.walkthrough_required
            )
        )
        return True


class PathfinderCandidatePreferences(object):

    def __init__(
            self,
            candidate_id: str,
            account_preferences: List[AccountPreferences],
            function_preferences: List[FunctionPreferences],
            grade_preferences: List[GradePreferences],
            location_preferences: List[LocationPreferences],
            manager_preferences: List[ManagerPreferences],
            skill_preferences: List[SkillPreferences],
            role_preferences: List[RolePreferences],
            title_preferences: List[TitlePreferences]
    ):
        self.candidate_id = candidate_id
        self.accounts = account_preferences
        self.functions = function_preferences
        self.grades = grade_preferences
        self.locations = location_preferences
        self.managers = manager_preferences
        self.skills = skill_preferences
        self.roles = role_preferences
        self.titles = title_preferences
        self.events =[]

    def update_candidate_profile_timestamp(self):
        try:
            self.events.append(
                pathfinder_events.UpdateCandidateProfileTimestamp(
                    self.candidate_id
                )
            )
            return True
        except Exception as e:
            print(f"Exception on update_candidate_profile_timestamp of preference update : {e} ")

class PathfinderJob(object):

    def __init__(
            self,
            pathfinder_job: Job
    ):
        self.job_id = pathfinder_job.job_id
        self.demand_status = pathfinder_job.demand_status
        self.start_date = pathfinder_job.start_date
        self.end_date = pathfinder_job.end_date
        self.title = pathfinder_job.title
        self.apply_by = pathfinder_job.apply_by
        self.posted_date = pathfinder_job.posted_date
        self.job_description = pathfinder_job.job_description
        self.location_id = pathfinder_job.location_id
        self.account_id = pathfinder_job.account_id
        self.project_id = pathfinder_job.project_id
        self.resource_manager_id = pathfinder_job.resource_manager_id
        self.hiring_manager_id = pathfinder_job.hiring_manager_id
        self.open_positions = pathfinder_job.open_positions
        self.education_qualification = pathfinder_job.education_qualification
        self.grade_id = pathfinder_job.grade_id
        self.sub_grade_id = pathfinder_job.sub_grade_id
        self.experience_upper = pathfinder_job.experience_upper
        self.experience_lower = pathfinder_job.experience_lower
        self.domain_id = pathfinder_job.domain_id
        self.shift = pathfinder_job.shift
        self.practice_id = pathfinder_job.practice_id
        self.function_id = pathfinder_job.function_id
        self.bu_id = pathfinder_job.bu_id
        self.role_id = pathfinder_job.role_id
        self.department_id = pathfinder_job.department_id
        self.external_job_code = pathfinder_job.external_job_code
        self.hot_job = pathfinder_job.hot_job
        self.position_start_date = pathfinder_job.position_start_date
        self.primary_skills = pathfinder_job.primary_skills
        self.secondary_skills = pathfinder_job.secondary_skills
        self.additional_skills = pathfinder_job.additional_skills
        self.events = []

    def upsert_elastic(self):
        self.events.append(
            pathfinder_events.UpsertJobOnElastic(
                self.job_id,
                self.demand_status,
                self.start_date,
                self.end_date,
                self.title,
                self.apply_by,
                self.posted_date,
                self.job_description,
                self.location_id,
                self.account_id,
                self.project_id,
                self.resource_manager_id,
                self.hiring_manager_id,
                self.open_positions,
                self.education_qualification,
                self.grade_id,
                self.sub_grade_id,
                self.experience_upper,
                self.experience_lower,
                self.domain_id,
                self.shift,
                self.practice_id,
                self.function_id,
                self.bu_id,
                self.role_id,
                self.department_id,
                self.external_job_code,
                self.hot_job,
                self.position_start_date,
                self.primary_skills,
                self.secondary_skills,
                self.additional_skills
            )
        )
        return True


class PathfinderApplications(object):
    def __init__(self, pathfinder_applications: Applications):
        self.job_id = pathfinder_applications.job_id
        self.candidate_id = pathfinder_applications.candidate_id
        self.application_status = pathfinder_applications.application_status
        self.rejection_reason = pathfinder_applications.rejection_reason
        self.applied_on = pathfinder_applications.applied_on
        self.events = []

    def upsert_applications_elastic(self):
        self.events.append(
            pathfinder_events.UpsertApplicationsOnElastic(
                self.job_id,
                self.candidate_id,
                self.application_status,
                self.rejection_reason,
                self.applied_on
            )
        )
