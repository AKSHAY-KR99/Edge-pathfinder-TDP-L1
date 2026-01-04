# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Optional


class PathfinderEvent:
    pass


@dataclass
class UpdateResumeExtension(PathfinderEvent):
    candidate_id: str
    resume_ext: str


@dataclass
class UpsertJobOnElastic(PathfinderEvent):
    job_id: str
    demand_status: str
    start_date: str
    end_date: str
    title: str
    apply_by: Optional[str]
    posted_date: str
    job_description: str
    location_id: str
    account_id: Optional[str]
    project_id: str
    resource_manager_id: Optional[str]
    hiring_manager_id: Optional[str]
    open_positions: int
    education_qualification: Optional[str]
    grade_id: str
    sub_grade_id: Optional[str]
    experience_upper: Optional[int]
    experience_lower: Optional[int]
    domain_id: Optional[str]
    shift: Optional[str]
    practice_id: Optional[str]
    function_id: Optional[str]
    bu_id: Optional[str]
    role_id: Optional[str]
    department_id: Optional[str]
    external_job_code: Optional[str]
    hot_job: Optional[bool]
    position_start_date: Optional[str]
    primary_skills: List[str]
    secondary_skills: List[str]
    additional_skills: Optional[List[str]]


@dataclass
class UpsertCandidateOnElastic(PathfinderEvent):
    candidate_id: str
    first_name: str
    last_name: str
    email: str
    title: str
    date_of_joining: str
    subsidiary_id: Optional[str]
    role_id: str
    location_id: str
    function: Optional[str]
    line_manager_id: Optional[str]
    picture_url: Optional[str]
    resume_url: Optional[str]
    grade_id: str
    sub_grade_id: Optional[str]
    linkedin: Optional[str]
    twitter: Optional[str]
    stackoverflow: Optional[str]
    github: Optional[str]
    new_user: bool
    resume_ext: Optional[str]
    total_exp: Optional[int]
    applying_jobs: Optional[bool]
    employment_type: Optional[str]
    walkthrough_required: Optional[str]


@dataclass
class UpsertApplicationsOnElastic(PathfinderEvent):
    job_id: str
    candidate_id: List[str]
    application_status: str
    rejection_reason: Optional[str]
    applied_on: str


@dataclass
class UpdateCandidateProfileTimestamp(PathfinderEvent):
    candidate_id: str


@dataclass
class UpsertCandidateSkillOnElastic(PathfinderEvent):
    name: str
    skill_type: str
    proficiency: str
    candidate_id: str
    experience_in_years: int
    experience_in_months: int
    last_used_month: int
    last_used_year: int
    cand_skill_id: str


@dataclass
class UpdateCandidateSkillOnElastic(PathfinderEvent):
    name: str
    skill_type: str
    proficiency: str
    candidate_id: str
    experience_in_years: int
    experience_in_months: int
    last_used_month: int
    last_used_year: int
    cand_skill_id: str


@dataclass
class UpsertCandidateCertificateElastic(PathfinderEvent):
    title: str
    certificate_id: str
    skills: List
    certificate_url: str
    image_url: str
    valid_from: str
    valid_to: str
    issued_by: str
    candidate_id: str
    expires: bool
    file_name: str
    cand_cert_id: str


@dataclass
class UpdateCandidateCertificateElastic(PathfinderEvent):
    title: str
    certificate_id: str
    skills: List
    certificate_url: str
    image_url: str
    valid_from: str
    valid_to: str
    issued_by: str
    candidate_id: str
    expires: bool
    file_name: str
    cand_cert_id: str


@dataclass
class UpsertCandidateProjectElastic(PathfinderEvent):
    candidate_id: str
    project_name: str
    project_id: str
    assignment_start_date: str
    assignment_end_date: str
    responsibilities: str
    is_current_employee: bool
    skills: List[str]
    role_id: str
    account_id: str
    allocation_percentage: int
    members: List[str]
    parsed_role_name: Optional[str]
    cand_proj_id: str
    is_company_project: Optional[bool]


@dataclass
class UpdateCandidateProjectElastic(PathfinderEvent):
    candidate_id: str
    project_name: str
    project_id: str
    assignment_start_date: str
    assignment_end_date: str
    responsibilities: str
    is_current_employee: bool
    skills: List[str]
    role_id: str
    account_id: str
    allocation_percentage: int
    members: List[str]
    parsed_role_name: Optional[str]
    cand_proj_id: str
    is_company_project: Optional[bool]


@dataclass
class UpsertWorkExperienceElastic(PathfinderEvent):
    candidate_id: str
    title: str
    start_date: str
    end_date: str
    company: str
    employment_type: str
    location: str
    responsibilities: str
    current_working_status: bool
    cand_work_exp_id: str


@dataclass
class UpdateWorkExperienceElastic(PathfinderEvent):
    candidate_id: str
    title: str
    start_date: str
    end_date: str
    company: str
    employment_type: str
    location: str
    responsibilities: str
    current_working_status: bool
    cand_work_exp_id: str


@dataclass
class UpsertCandidateEducationElastic(PathfinderEvent):
    candidate_id: str
    institute: str
    course: str
    start_date: str
    end_date: str
    location_id: Optional[str]
    score: str
    studying: bool
    cand_education_id: str


@dataclass
class UpdateCandidateEducationElastic(PathfinderEvent):
    candidate_id: str
    institute: str
    course: str
    start_date: str
    end_date: str
    location_id: Optional[str]
    score: str
    studying: bool
    cand_education_id: str


@dataclass
class UpsertCandidateVisaElastic(PathfinderEvent):
    candidate_id: str
    visa_type: str
    country: str
    valid_from: date
    valid_till: date
    cand_visa_id: str


@dataclass
class UpdateCandidateVisaElastic(PathfinderEvent):
    candidate_id: str
    visa_type: str
    country: str
    valid_from: date
    valid_till: date
    cand_visa_id: str


@dataclass
class DeleteCandidateVisaFromElastic(PathfinderEvent):
    cand_visa_id: str
    cand_id: str


@dataclass
class DeleteCandidateCertFromElastic(PathfinderEvent):
    cand_cert_id: str
    cand_id: str


@dataclass
class DeleteCandidateEducationFromElastic(PathfinderEvent):
    cand_education_id: str
    cand_id: str


@dataclass
class DeleteCandidateProjectFromElastic(PathfinderEvent):
    cand_proj_id: str
    cand_id: str


@dataclass
class DeleteCandidateSkillFromElastic(PathfinderEvent):
    cand_skill_id: str
    cand_id: str


@dataclass
class DeleteCandidateWorkExpFromElastic(PathfinderEvent):
    cand_work_exp_id: str
    cand_id: str
