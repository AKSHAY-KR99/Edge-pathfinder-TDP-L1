# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import List, Optional, Dict
from dataclasses import dataclass


class MastersCommand:
    pass


@dataclass
class UpsertRole(MastersCommand):
    role_name: str
    role_id: str
    job_family_id: Optional[str]
    sub_job_family_id: Optional[str]
    grade_id: Optional[str]
    sub_grade_id: Optional[str]
    career_stream_id: Optional[str]
    job_titles: Optional[List[str]]
    role_description: Optional[str]
    role_type: Optional[str]
    is_active: Optional[bool]


@dataclass
class CreateRole(MastersCommand):
    role_name: str
    role_id: str
    job_family_id: Optional[str]
    sub_job_family_id: Optional[str]
    grade_id: Optional[str]
    sub_grade_id: Optional[str]
    career_stream_id: Optional[str]
    job_titles: Optional[List[str]]
    role_description: Optional[str]


@dataclass
class UpdateRole(MastersCommand):
    id: str
    role_name: str
    role_id: str
    job_family_id: Optional[str]
    sub_job_family_id: Optional[str]
    grade_id: Optional[str]
    sub_grade_id: Optional[str]
    career_stream_id: Optional[str]
    job_titles: Optional[List[str]]
    role_description: Optional[str]


@dataclass
class UpsertLocation(MastersCommand):
    city: str
    country: str
    state: str
    post_code: Optional[str]
    time_zone: Optional[str]
    is_active: Optional[bool]


@dataclass
class CreateLocation(MastersCommand):
    city: str
    country: str
    state: str
    post_code: Optional[str]
    time_zone: Optional[str]


@dataclass
class UpdateLocation(MastersCommand):
    id: str
    city: str
    country: str
    state: str
    post_code: Optional[str]
    time_zone: Optional[str]


@dataclass
class UpsertGrade(MastersCommand):
    grade_code: str
    grade_description: str
    grade_level: Optional[int]
    exp_min: int
    exp_max: int


@dataclass
class CreateGrade(MastersCommand):
    grade_code: str
    grade_description: str
    grade_level: Optional[int]
    sub_grades: Optional[List[dict]]
    exp_min: int
    exp_max: int


@dataclass
class UpdateGrade(MastersCommand):
    id: str
    grade_code: str
    grade_description: str
    grade_level: Optional[int]
    exp_min: int
    exp_max: int


@dataclass
class CreateSubGrade(MastersCommand):
    sub_grade_code: str
    sub_grade_description: str
    sub_grade_level: Optional[int]
    grade_id: str


@dataclass
class UpdateSubGrade(MastersCommand):
    id: str
    sub_grade_code: str
    sub_grade_description: str
    sub_grade_level: Optional[int]
    grade_id: str


@dataclass
class UpsertAccount(MastersCommand):
    account_id: str
    account_name: str


@dataclass
class UpsertPractice(MastersCommand):
    practice_id: str
    practice_name: str


@dataclass
class CreateAccount(MastersCommand):
    account_id: str
    account_name: str


@dataclass
class UpdateAccount(MastersCommand):
    id: str
    account_id: str
    account_name: str


@dataclass
class UpsertFunction(MastersCommand):
    function_name: str
    short_name: str
    description: Optional[str]
    function_status: str
    primary_parent: Optional[str]
    secondary_parents: Optional[List[str]]
    primary_location: Optional[str]
    other_locations: Optional[List[str]]
    cost_center: Optional[str]


@dataclass
class CreateFunction(MastersCommand):
    function_name: str
    short_name: str
    description: Optional[str]
    function_status: str
    primary_parent: Optional[str]
    secondary_parents: Optional[List[str]]
    primary_location: Optional[str]
    other_locations: Optional[List[str]]
    cost_center: Optional[str]


@dataclass
class UpdateFunction(MastersCommand):
    id: str
    function_name: str
    short_name: str
    description: Optional[str]
    function_status: str
    primary_parent: Optional[str]
    primary_location: Optional[str]
    default_currency: Optional[Dict]
    other_currencies: Optional[List[Dict]]
    cost_center: Optional[str]


@dataclass
class CreateOrganisation(MastersCommand):
    org_id: str
    org_name: str
    org_status: str
    short_name: str
    cost_center: str
    effective_date: str


@dataclass
class UpdateOrganisation(MastersCommand):
    id: str
    org_id: str
    org_name: str
    org_status: str
    short_name: str
    cost_center: str
    effective_date: str


@dataclass
class CreateSubsidiary(MastersCommand):
    subsidiary_id: str
    name: str
    status: str
    short_name: str
    cost_center: str
    effective_date: str
    description: str
    primary_industry: str
    organisation_id: str


@dataclass
class UpdateSubsidiary(MastersCommand):
    id: str
    subsidiary_id: str
    name: str
    status: str
    short_name: str
    cost_center: str
    effective_date: str
    description: str
    primary_industry: str
    organisation_id: str


@dataclass
class CreateSkill(MastersCommand):
    skill_id: str
    skill_name: str


@dataclass
class UpdateSkill(MastersCommand):
    id: str
    skill_id: str
    skill_name: str


@dataclass
class CreateTitle(MastersCommand):
    title_id: str
    title_name: str


@dataclass
class UpdateTitle(MastersCommand):
    id: str
    title_id: str
    title_name: str


@dataclass
class CreateJobFamily(MastersCommand):
    job_family_id: str
    job_family_name: str


@dataclass
class CreateCareerStream(MastersCommand):
    career_stream_id: str
    career_stream_name: str

@dataclass
class UpsertCertificateMaster(MastersCommand):
    certificate_id: str
    certificate_name: str
    issued_by: str
    certification_url: str
    skills: List[str]
    effective_date: Optional[str]
    validity: Optional[str]
    activate: Optional[bool]


@dataclass
class CreateCertificateMaster(MastersCommand):
    certificate_id: str
    certificate_name: str
    issued_by: str
    certification_url: str
    skills: List[str]
    effective_date: str
    validity: str
    activate: bool


@dataclass
class UpdateCertificateMaster(MastersCommand):
    id: str
    certificate_id: str
    certificate_name: str
    issued_by: str
    certification_url: str
    skills: Optional[List[str]]
    effective_date: Optional[str]
    validity: Optional[str]
    activate: Optional[bool]


@dataclass
class UpsertVisaMaster(MastersCommand):
    visa_country: str
    category: str
    visa_type: str
    description: str


@dataclass
class CreateVisaMaster(MastersCommand):
    visa_country: str
    category: str
    visa_type: str
    description: str


@dataclass
class UpdateVisaMaster(MastersCommand):
    id: str
    visa_country: str
    category: str
    visa_type: str
    description: str
