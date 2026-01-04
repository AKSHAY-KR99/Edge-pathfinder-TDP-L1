# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from dataclasses import dataclass
from typing import List, Optional, Dict


class PathfinderCommand:
    pass


@dataclass
class CreateCandidate(PathfinderCommand):
    candidate_id: str
    first_name: str
    last_name: str
    email: str
    title: str
    date_of_joining: str
    subsidiary_id: Optional[str]
    role_id: str
    location_id: Optional[str]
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
    tenant_id: str
    client_id: str


@dataclass
class UpdateCandidate(PathfinderCommand):
    candidate_id: str
    first_name: str
    last_name: str
    email: str
    title: str
    date_of_joining: str
    subsidiary_id: Optional[str]
    role_id: str
    location_id: Optional[str]
    function: Optional[str]
    line_manager_id: Optional[str]
    picture_url: Optional[str]
    resume_url: Optional[str]
    grade_id: str
    sub_grade_id:str
    linkedin: Optional[str]
    twitter: Optional[str]
    stackoverflow: Optional[str]
    github: Optional[str]
    new_user: bool
    resume_ext: Optional[str]
    resume_size: Optional[str]
    resume_uploaded_name: Optional[str]
    resume_uploaded_date: Optional[str]
    total_exp: Optional[int]
    applying_jobs: bool
    employment_type: Optional[str]
    walkthrough_required: Optional[bool]


@dataclass
class UpdateIngestionCandidate(PathfinderCommand):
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
    walkthrough_required: Optional[bool]
    resume_size: Optional[str]
    resume_uploaded_name: Optional[str]
    resume_uploaded_date: Optional[str]


@dataclass
class UpdateCandidateOnboardingStatus(PathfinderCommand):
    candidate_id: str
    new_user: bool


@dataclass
class UpdateSocialProfile(PathfinderCommand):
    candidate_id: str
    linkedin: str
    twitter: str
    stackoverflow: str
    github: str


@dataclass
class UpsertSkill(PathfinderCommand):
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
class UpdateSkill(PathfinderCommand):
    id: str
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
class DeleteSkill(PathfinderCommand):
    id: str
    skill_details: List[str]


@dataclass
class UpsertApplicationsIngestion(PathfinderCommand):
    job_id: str
    candidate_id: str
    application_status: str
    rejection_reason: str
    applied_on: str


@dataclass
class CreateApplications(PathfinderCommand):
    job_id: str
    candidate_id: str


@dataclass
class WithdrawApplication(PathfinderCommand):
    job_id: str
    candidate_id: str
    applied_on: str


@dataclass
class UpsertCandidateProject(PathfinderCommand):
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
class UpdateCandidateProject(PathfinderCommand):
    id: str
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
    allocation_percentage: Optional[int]
    members: Optional[List[str]]
    cand_proj_id: str
    parsed_role_name: Optional[str]
    is_company_project: Optional[bool]


@dataclass
class UpsertJobProject(PathfinderCommand):
    name: str
    short_name: Optional[str]
    project_id: str
    status: str
    cost_center: Optional[str]
    effective_date: Optional[str]
    start_date: str
    end_date: str
    description: Optional[str]
    account_id: str
    subsidiary_id: Optional[str]
    skills: Optional[List[str]]


@dataclass
class CreateJobProject(PathfinderCommand):
    name: str
    short_name: Optional[str]
    project_id: str
    status: str
    cost_center: Optional[str]
    effective_date: Optional[str]
    start_date: str
    end_date: str
    description: Optional[str]
    account_id: Optional[str]
    subsidiary_id: Optional[str]
    skills: Optional[List[str]]


@dataclass
class UpsertCandidateCertificate(PathfinderCommand):
    title: str
    certificate_id: str
    skills: List[str]
    certificate_url: str
    image_url: str
    valid_from: str
    valid_to: str
    issued_by: str
    candidate_id: str
    expires: bool
    extension_type: Optional[str]
    file_name: Optional[str]
    cand_cert_id: str


@dataclass
class UpdateCandidateCertificate(PathfinderCommand):
    id: str
    title: str
    certificate_id: str
    skills: List[str]
    certificate_url: str
    image_url: str
    valid_from: str
    valid_to: str
    issued_by: str
    candidate_id: str
    expires: bool
    extension_type: Optional[str]
    file_name: Optional[str]
    cand_cert_id: str


@dataclass
class DeleteCandidateCertificate(PathfinderCommand):
    id: str
    certificate_details: List[str]


@dataclass
class UpsertEducation(PathfinderCommand):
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
class UpdateEducation(PathfinderCommand):
    id: str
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
class UpsertWorkExperience(PathfinderCommand):
    candidate_id: str
    title: str
    start_date: str
    end_date: str
    company: str
    employment_type: str
    location_id: Optional[str]
    responsibilities: Optional[str]
    current_working_status: bool
    cand_work_exp_id: str


@dataclass
class UpdateWorkExperience(PathfinderCommand):
    id: str
    candidate_id: str
    title: str
    start_date: str
    end_date: str
    company: str
    employment_type: str
    location_id: Optional[str]
    responsibilities: Optional[str]
    current_working_status: bool
    cand_work_exp_id: str


@dataclass
class UpsertPreferences(PathfinderCommand):
    candidate_id: str
    accounts: List[str]
    functions: List[str]
    grades: List[str]
    locations: List[str]
    managers: List[str]
    skills: List[str]
    roles: List[str]
    titles: List[str]


@dataclass
class CreateSpecialization(PathfinderCommand):
    id: str
    candidate_id: str
    specialization_name: str
    specialization_reason: str
    specialization_interest: bool
    specialization_skills: List[dict]
    active: bool


@dataclass
class UpdateSpecialization(PathfinderCommand):
    id: str
    candidate_id: str
    specialization_name: str
    specialization_reason: str
    specialization_interest: bool
    specialization_skills: List[dict]
    active: bool


@dataclass
class UpsertVisaDetails(PathfinderCommand):
    candidate_id: str
    visa_type: str
    country: str
    valid_from: str
    valid_till: str
    cand_visa_id: str


@dataclass
class UpdateVisaDetails(PathfinderCommand):
    id: str
    candidate_id: str
    visa_type: str
    country: str
    valid_from: str
    valid_till: str
    cand_visa_id: str


@dataclass
class CreateBookmark(PathfinderCommand):
    candidate_id: str
    job_id: str


@dataclass
class ExpressInterest(PathfinderCommand):
    candidate_id: str
    job_id: str


@dataclass
class CreateJobFeedback(PathfinderCommand):
    candidate_id: str
    job_id: str
    preferred: bool
    rating: int
    relevant: List[str]
    reason: str


@dataclass
class UpsertApplicableTitles(PathfinderCommand):
    candidate_id: str
    titles: List[str]


@dataclass
class UpsertApplicableDomains(PathfinderCommand):
    candidate_id: str
    domains: List[str]


@dataclass
class CreateSpecializationFeedback(PathfinderCommand):
    candidate_id: str
    specialization_id: str
    liked: bool
    rank: int
    feedback: str
    skills: List[str]


@dataclass
class AddCandidateInterestedSkills(PathfinderCommand):
    candidate_id: str
    skill_name: str


@dataclass
class AddSkillFeedback(PathfinderCommand):
    candidate_id: str
    skill_name: str
    liked: bool
    rank: int
    feedback: str


@dataclass
class RevokeSpecializationInterest(PathfinderCommand):
    candidate_id: str
    specialization_id: str


@dataclass
class RevokeSkillInterest(PathfinderCommand):
    candidate_id: str
    id: str


@dataclass
class ExpressInterestRole(PathfinderCommand):
    candidate_id: str
    role_id: str


@dataclass
class BookmarkCareerPath(PathfinderCommand):
    candidate_id: str
    role_name: str
    role_id: str


@dataclass
class DeleteBookmarkCareerPath(PathfinderCommand):
    id: str


@dataclass
class DeleteEducation(PathfinderCommand):
    id: str


@dataclass
class DeleteWorkExperience(PathfinderCommand):
    id: str
    work_experience_details: List[str]


@dataclass
class DeleteVisaDetails(PathfinderCommand):
    id: str


@dataclass
class DeleteCandidateVisa(PathfinderCommand):
    cand_visa_id: str


@dataclass
class DeleteCandidateEducation(PathfinderCommand):
    cand_education_id: str


@dataclass
class DeleteCandidateCert(PathfinderCommand):
    cand_cert_id: str


@dataclass
class DeleteCandidateProject(PathfinderCommand):
    cand_proj_id: str


@dataclass
class DeleteCandidateSkill(PathfinderCommand):
    cand_skill_id: str


@dataclass
class DeleteCandidateWorkExperience(PathfinderCommand):
    cand_work_exp_id: str


@dataclass
class DeleteBookmark(PathfinderCommand):
    id: str


@dataclass
class RevokeInterestCareerPath(PathfinderCommand):
    candidate_id: str
    role_id: str
    active: bool


@dataclass
class CandidateCourses(PathfinderCommand):
    candidate_id: str
    course_id: str


@dataclass
class MarkCourse(PathfinderCommand):
    candidate_id: str
    course_id: str


@dataclass
class UpsertJob(PathfinderCommand):
    job_id: str
    demand_status: str
    start_date: str
    end_date: str
    title: str
    apply_by:  Optional[str]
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
class DeleteJob(PathfinderCommand):
    job_id: str


@dataclass
class AddSkillCourse(PathfinderCommand):
    course_id: str
    skill: str
    candidate_id: str


@dataclass
class DeleteSkillCourse(PathfinderCommand):
    course_id: str
    skill: str
    candidate_id: str


@dataclass
class UpsertCandidateRoleSkills(PathfinderCommand):
    candidate_id: str
    role_id: str
    title: str
    skills: List[str]


@dataclass
class UpsertGradeIngestion(PathfinderCommand):
    job_id: str
    job_name: str
    low_grade: str
    high_grade: str


@dataclass
class UpsertSubGradeIngestion(PathfinderCommand):
    job_id: str
    job_name: str
    low_subgrade: str
    high_subgrade: str


@dataclass
class UpsertJobFunctionIngestion(PathfinderCommand):
    job_id: str
    job_name: str
    function_id: str
