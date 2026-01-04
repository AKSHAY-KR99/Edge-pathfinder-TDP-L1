# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import pytz
from uuid import uuid4
from datetime import datetime
from sqlalchemy import (
    Table, MetaData, Column, Integer, String, Date, ForeignKey,
    event, Text, ARRAY, Boolean, DateTime
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func


tz = pytz.timezone('Asia/Kolkata')


GlobalBase = declarative_base(name="GlobalBase")


global_user = Table(
    'user_details', GlobalBase.metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('username', String(100), unique=True, nullable=False),
    Column('password', String(100), nullable=False),
    Column('active', Boolean, nullable=True),
    Column('verification', Boolean, nullable=True),
    Column('tenant_id', String(200), nullable=False),
    Column('client_id', String(100), nullable=False),
    Column('app_id', String(50), nullable=False)
)

metadata = MetaData()

candidate = Table(
    'candidate', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), unique=True, nullable=False),
    Column('first_name', String(50), nullable=False),
    Column('last_name', String(50), nullable=False),
    Column('email', String(50), nullable=False),
    Column('title', String(100), nullable=False),
    Column('date_of_joining', Date, nullable=False),
    Column('subsidiary_id', UUID(as_uuid=True), ForeignKey('subsidiary.id'), nullable=True),
    Column('role_id', UUID(as_uuid=True), ForeignKey('role.id'), nullable=False),
    Column('location_id', UUID(as_uuid=True), ForeignKey('location.id'), nullable=False),
    Column('function', String(100), nullable=True),
    Column('line_manager_id', String(50), nullable=True),
    Column('picture_url', Text, nullable=True),
    Column('resume_url', Text, nullable=True),
    Column('grade_id', UUID(as_uuid=True), ForeignKey('grade.id'), nullable=False),
    Column('sub_grade_id', UUID(as_uuid=True), ForeignKey('sub_grade.id'), nullable=True),
    Column('linkedin', String(300), nullable=True),
    Column('twitter', String(300), nullable=True),
    Column('stackoverflow', String(300), nullable=True),
    Column('github', String(300), nullable=True),
    Column('new_user', Boolean, nullable=False),
    Column('resume_ext', String(10), nullable=True),
    Column('total_exp', Integer, nullable=True),
    Column('applying_jobs', Boolean, nullable=True, default=True),
    Column('resume_size', String(50), nullable=True),
    Column('resume_uploaded_name', String(100), nullable=True),
    Column('resume_uploaded_date', DateTime, nullable=True),
    Column('employment_type', String(100), nullable=True),
    Column('update_time', DateTime(timezone=True), nullable=False, default=datetime.now(tz)),
    Column('walkthrough_required', Boolean, nullable=True)
)

subsidiary = Table(
    'subsidiary', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('name', String(100), nullable=False),
    Column('short_name', String(10), nullable=False),
    Column('subsidiary_id', String(50), nullable=False, unique=True),
    Column('cost_center', String(100), nullable=False),
    Column('effective_date', DateTime(timezone=True), nullable=False, default=datetime.now(tz)),
    Column('description', Text, nullable=False),
    Column('primary_industry', String(50), nullable=False),
    Column('organisation_id', UUID(as_uuid=True), nullable=False),
)

job_family = Table(
    'job_family', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('job_family_id', String(50), nullable=False),
    Column('job_family_name', String(200), nullable=False),
)

sub_job_family = Table(
    'sub_job_family', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('sub_job_family_id', String(50), nullable=False),
    Column('sub_job_family_name', String(50), nullable=False),
    Column('job_family_id', UUID(as_uuid=True), ForeignKey('job_family.id'), nullable=False)
)

career_stream = Table(
    'career_stream', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('career_stream_id', String(50), nullable=False, index=True),
    Column('career_stream_name', String(100), nullable=False, index=True)
)

role = Table(
    'role', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('role_name', String(100), nullable=False, index=True),
    Column('role_id', String(50), nullable=False, index=True),
    Column('job_family_id', UUID(as_uuid=True), ForeignKey('job_family.id'), nullable=True),
    Column('sub_job_family_id', UUID(as_uuid=True), ForeignKey('sub_job_family.id'), nullable=True),
    Column('grade_id', UUID(as_uuid=True), ForeignKey('grade.id'), nullable=True),
    Column('sub_grade_id', UUID(as_uuid=True), ForeignKey('sub_grade.id'), nullable=True),
    Column('career_stream_id', UUID(as_uuid=True), ForeignKey('career_stream.id'), nullable=True),
    Column('job_titles', ARRAY(String(128)), nullable=True),
    Column('role_description', String(5000), nullable=True),
    Column('role_type', String(100), nullable=True),
    Column('is_active', Boolean, nullable=True)
)

organisation = Table(
    'organisation', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('org_name', String(100), nullable=False),
    Column('short_name', String(10), nullable=False),
    Column('organisation_id', String(100), nullable=False, unique=True),
    Column('org_status', String(50), nullable=False, default="active"),
    Column('cost_center', String(255), nullable=False),
    Column('effective_date', Date, default=datetime.now(tz), nullable=False)
)

skill = Table(
    'skill', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('name', String(100), nullable=False),
    Column('skill_type', String(50), nullable=False),
    Column('candidate_id', String(50), ForeignKey("candidate.candidate_id"), nullable=True),
    Column('proficiency', String(50), nullable=False),
    Column('experience_in_years', Integer, nullable=True),
    Column('experience_in_months', Integer, nullable=True),
    Column('last_used_month', Integer),
    Column('last_used_year', Integer),
    Column('cand_skill_id', String(100), nullable=True)
)

certificate = Table(
    'certificate', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('title', String(128), nullable=False),
    Column('certificate_id', String(128), nullable=False),
    Column('skills', ARRAY(String(128))),
    Column('certificate_url', Text()),
    Column('image_url', Text()),
    Column('valid_from', Date),
    Column('valid_to', Date),
    Column('issued_by', String(200)),
    Column('candidate_id', String(50), ForeignKey("candidate.candidate_id"), nullable=False),
    Column('expires', Boolean, default=False),
    Column('file_name', String(200), nullable=True),
    Column('cand_cert_id', String(100), nullable=True)
)

project_candidate = Table(
    'project_candidate', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), ForeignKey("candidate.candidate_id"), nullable=False),
    Column('project_name', String(100), nullable=False),
    Column('project_id', String(50), nullable=False),
    Column('assignment_start_date', Date, nullable=False),
    Column('assignment_end_date', Date, nullable=False),
    Column('responsibilities', Text(), nullable=True),
    Column('is_current_employee', Boolean, nullable=True),
    Column('skills', ARRAY(String(128)), nullable=False),
    Column('role_id', UUID(as_uuid=True), ForeignKey("role.id"), nullable=True),
    Column('account_id', UUID(as_uuid=True), ForeignKey('account.id'), nullable=True),
    Column('allocation_percentage', Integer, nullable=True),
    Column('members', ARRAY(String(128)), nullable=True),
    Column('parsed_role_name', String(200), nullable=True),
    Column('is_company_project', Boolean, nullable=True),
    Column('cand_proj_id', String(100), nullable=True)
)

project_job = Table(
    'project_job', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('name', String(100), nullable=False),
    Column('short_name', String(50), nullable=True),
    Column('project_id', String(100), nullable=False, unique=True),
    Column('status', String(50), nullable=False, default="open"),
    Column('cost_center', String(255), nullable=True),
    Column('effective_date', Date, default=datetime.now(tz), nullable=True),
    Column('start_date', Date, nullable=True),
    Column('end_date', Date, nullable=False),
    Column('description', Text(), nullable=True),
    Column('account_id', UUID(as_uuid=True), ForeignKey("account.id"), nullable=True),
    Column('subsidiary_id', UUID(as_uuid=True), ForeignKey("subsidiary.id"), nullable=True),
    Column('skills', ARRAY(String(128)), nullable=True),
)

location = Table(
    'location', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('city', String(255), nullable=False, index=True),
    Column('country', String(255), nullable=False, index=True),
    Column('state', String(255), nullable=False, index=True),
    Column('post_code', String(50), nullable=True),
    Column('time_zone', String(100), nullable=True),
    Column('campus', String(50), nullable=True),
    Column('is_active', Boolean, nullable=True)
)

grade = Table(
    'grade', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('grade_code', String(50), nullable=False, index=True),
    Column('grade_description', String(50), nullable=False),
    Column('level', Integer, nullable=True),
    Column('exp_min', Integer, nullable=True),
    Column('exp_max', Integer, nullable=True)
)

sub_grade = Table(
    'sub_grade', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('grade_id', UUID(as_uuid=True), ForeignKey('grade.id'), nullable=False, unique=False),
    Column('sub_grade_code', String(50), nullable=False),
    Column('sub_grade_description', String(50), nullable=False),
    Column('level', Integer, nullable=True)
)

preferences = Table(
    'preferences', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), ForeignKey("candidate.candidate_id"), nullable=False, unique=True),
)

account = Table(
    'account', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('account_id', String(50), nullable=False),
    Column('account_name', String(50), nullable=False)
)

account_preferences = Table(
    'account_preferences', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('preferences_id', UUID(as_uuid=True), ForeignKey('preferences.id'), nullable=False),
    Column('account_id', UUID(as_uuid=True), ForeignKey('account.id'), nullable=False)
)

function = Table(
    'function', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('function_name', String(200), nullable=False),
    Column('short_name', String(50), nullable=False),
    Column('description', String(300), nullable=True),
    Column('function_status', String(50), nullable=False),
    Column('primary_parent', UUID(as_uuid=True), nullable=True),
    Column('secondary_parents', ARRAY(UUID(as_uuid=True)), nullable=True),
    Column('primary_location', UUID(as_uuid=True), ForeignKey('location.id'), nullable=True),
    Column('other_locations', ARRAY(UUID(as_uuid=True)), nullable=True),
    Column('cost_center', String(50), nullable=True)
)

function_preferences = Table(
    'function_preferences', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('preferences_id', UUID(as_uuid=True), ForeignKey('preferences.id'), nullable=False),
    Column('function_id', UUID(as_uuid=True), ForeignKey('function.id'), nullable=False)
)

grade_preferences = Table(
    'grade_preferences', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('preferences_id', UUID(as_uuid=True), ForeignKey('preferences.id'), nullable=False),
    Column('grade_id', UUID(as_uuid=True), ForeignKey('grade.id'), nullable=False)
)

location_preferences = Table(
    'location_preferences', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('preferences_id', UUID(as_uuid=True), ForeignKey('preferences.id'), nullable=False),
    Column('location_id', UUID(as_uuid=True), ForeignKey('location.id'), nullable=False)
)

manager_preferences = Table(
    'manager_preferences', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('preferences_id', UUID(as_uuid=True), ForeignKey('preferences.id'), nullable=False),
    Column('manager_id', String(50), ForeignKey('candidate.candidate_id'), nullable=False)
)

role_preferences = Table(
    'role_preferences', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('preferences_id', UUID(as_uuid=True), ForeignKey('preferences.id'), nullable=False),
    Column('role_id', UUID(as_uuid=True), ForeignKey('role.id'), nullable=False)
)

skill_preferences = Table(
    'skill_preferences', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('preferences_id', UUID(as_uuid=True), ForeignKey('preferences.id'), nullable=False),
    Column('skill_name', String(50), nullable=False)
)

title = Table(
    'title', metadata,
    Column('id', UUID(as_uuid=True, ), primary_key=True, default=uuid4, nullable=False),
    Column('title_id', String(50), nullable=False),
    Column('title_name', String(50), nullable=False)
)

title_preferences = Table(
    'title_preferences', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('preferences_id', UUID(as_uuid=True), ForeignKey('preferences.id'), nullable=False),
    Column('title', String(200), nullable=False)
)

education = Table(
    'education', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), ForeignKey("candidate.candidate_id"), nullable=False),
    Column('institute', String(255), nullable=False),
    Column('course', String(255), nullable=False),
    Column('start_date', Date, nullable=True),
    Column('end_date', Date, nullable=True),
    Column('location_id', UUID(as_uuid=True), ForeignKey('location.id'), nullable=True),
    Column('score', String(50), nullable=True),
    Column('studying', Boolean, nullable=True),
    Column('cand_education_id', String(100), nullable=True)

)

work_experience = Table(
    'work_experience', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), ForeignKey("candidate.candidate_id"), nullable=False),
    Column('title', String(100), nullable=False),
    Column('start_date', Date, nullable=True),
    Column('end_date', Date, nullable=True),
    Column('company', String(100), nullable=False),
    Column('employment_type', String(100), nullable=False),
    Column('location', UUID(as_uuid=True), ForeignKey('location.id'), nullable=True),
    Column('responsibilities', String(1500), nullable=True),
    Column('current_working_status', Boolean, nullable=True),
    Column('cand_work_exp_id', String(100), nullable=True)
)

currency = Table(
    'currency', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('currency_name', String(50), nullable=False),
    Column('value', Integer, nullable=False),
    Column('function_id', UUID(as_uuid=True), ForeignKey('function.id'), nullable=True)
)

skill_master = Table(
    'skill_master', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('skill_id', String(50), nullable=False),
    Column('skill_name', String(50), nullable=False)
)

specialization = Table(
    'specialization', metadata,
    Column('id', UUID(as_uuid=True, ), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), ForeignKey('candidate.candidate_id'), nullable=False),
    Column('specialization_name', String(50), nullable=False),
    Column('specialization_reason', String(100), nullable=True),
    Column('specialization_interest', Boolean, nullable=True),
    Column('active', Boolean, nullable=False),
    Column('update_time', DateTime(timezone=True), default=datetime.now(tz), nullable=True)
)

specialization_skills = Table(
    'specialization_skills', metadata,
    Column('id', UUID(as_uuid=True, ), primary_key=True, default=uuid4, nullable=False),
    Column('skill_name', String(50), nullable=False),
    Column('skill_type', String(50), nullable=False),
    Column('skill_proficiency', String(50), nullable=False),
    Column('specialization_id', UUID(as_uuid=True), ForeignKey('specialization.id'), nullable=False)
)

visa_details = Table(
    'visa_details', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), ForeignKey("candidate.candidate_id"), nullable=False),
    Column('visa_type', String(100), nullable=False),
    Column('country', String(100), nullable=False),
    Column('valid_from', Date, nullable=True),
    Column('valid_till', Date, nullable=True),
    Column('cand_visa_id', String(100), nullable=True)
)

job = Table(
    'job', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('job_id', String(100), nullable=False, unique=True),
    Column('demand_status', String(50), nullable=False),
    Column('start_date', Date, nullable=False),
    Column('end_date', Date, nullable=False),
    Column('title', String(200), nullable=False),
    Column('apply_by', Date, nullable=True),
    Column('posted_date', Date, nullable=False),
    Column('job_description', String(5000), nullable=False),
    Column('location_id', UUID(as_uuid=True), ForeignKey('location.id'), nullable=False),
    Column('account_id', UUID(as_uuid=True), ForeignKey('account.id'), nullable=True),
    Column('project_id', UUID(as_uuid=True), ForeignKey('project_job.id'), nullable=False),
    Column('resource_manager_id', String(50), ForeignKey("candidate.candidate_id"), nullable=True),
    Column('hiring_manager_id', String(50), ForeignKey("candidate.candidate_id"), nullable=True),
    Column('open_positions', Integer, nullable=False),
    Column('education_qualification', String(200), nullable=True),
    Column('grade_id', UUID(as_uuid=True), ForeignKey('grade.id'), nullable=False),
    Column('sub_grade_id', UUID(as_uuid=True), ForeignKey('sub_grade.id'), nullable=True),
    Column('experience_upper', Integer, nullable=True),
    Column('experience_lower', Integer, nullable=True),
    Column('domain_id', UUID(as_uuid=True), ForeignKey('domain.id'), nullable=True),
    Column('shift', String(100), nullable=True),
    Column('practice_id', UUID(as_uuid=True), ForeignKey('practice.id'), nullable=True),
    Column('function_id', UUID(as_uuid=True), ForeignKey('function.id'), nullable=True),
    Column('bu_id', UUID(as_uuid=True), ForeignKey('business_unit.id'), nullable=True),
    Column('role_id', UUID(as_uuid=True), ForeignKey('role.id'), nullable=True),
    Column('department_id', UUID(as_uuid=True), ForeignKey('department.id'), nullable=True),
    Column('external_job_code', String(100), nullable=True),
    Column('hot_job', Boolean, nullable=True),
    Column('position_start_date', Date, nullable=True),
    Column('primary_skills', ARRAY(String(255)), nullable=False),
    Column('secondary_skills', ARRAY(String(255)), nullable=False),
    Column('additional_skills', ARRAY(String(255)), nullable=True),
    Column('update_time', DateTime(timezone=True), nullable=False, default=datetime.now(tz))
)

applications = Table(
    'applications', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('job_id', String(100), nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('application_status', String(50), nullable=True),
    Column('rejection_reason', String(100), nullable=True),
    Column('applied_on', DateTime(timezone=True), default=datetime.now())
)

bookmark = Table(
    'bookmark', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('job_id', String(100), nullable=False),
    Column('update_time', DateTime(timezone=True), default=datetime.now(), nullable=True)
)

pf_filters = Table(
    'pf_filters', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('app_id', String(50), nullable=False),
    Column('filter_id', String(50), nullable=False),
    Column('display_name', String(100), nullable=True),
    Column('filter_type', String(100), nullable=False),
    Column('filter_category', String(100), nullable=False),
    Column('values', ARRAY(String(50)), nullable=True),
    Column('api', String(300), nullable=True),
    Column('api_method', String(10), nullable=True),
    Column('master_table', String(50), nullable=True),
    Column('allow_past_dates', String(50), nullable=True),
    Column('allow_future_dates', String(50), nullable=True)
)

domain = Table(
    'domain', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('domain_id', String(50), unique=True, nullable=False),
    Column('domain_name', String(50), nullable=False)
)

practice = Table(
    'practice', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('practice_id', String(50), unique=True, nullable=False),
    Column('practice_name', String(50), nullable=False)
)

express_interest = Table(
    'express_interest', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('job_id', String(100), nullable=False),
    Column('applied_on', DateTime(timezone=True), default=datetime.now(tz), nullable=True),
)

bu = Table(
    'business_unit', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('name', String(100), nullable=False),
    Column('short_name', String(100), nullable=False),
    Column('description', String(300), nullable=True),
    Column('status', String(10), nullable=False, default="active"),
    Column('primary_parent', UUID(as_uuid=True), nullable=True),
    Column('primary_location', UUID(as_uuid=True), nullable=True),
    Column('cost_center', String(50), nullable=True)
)

job_certificates = Table(
    'job_certificates', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('certificate_name', String(200), nullable=False),
    Column('certificate_id', String(100), nullable=False),
    Column('issued_by', String(100), nullable=True),
    Column('job_id', String(50), nullable=False)
)

job_feedback = Table(
    'job_feedback', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('job_id', String(100), nullable=False),
    Column('preferred', Boolean, nullable=True),
    Column('rating', Integer, nullable=True),
    Column('relevant', ARRAY(String(100)), nullable=True),
    Column('reason', String(50), nullable=False)
)

department = Table(
    'department', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('name', String(50), nullable=False),
    Column('short_name', String(50), nullable=False),
    Column('description', String(300), nullable=True),
    Column('status', String(50), nullable=False),
    Column('primary_parent', UUID(as_uuid=True), nullable=False),
    Column('secondary_parents', ARRAY(UUID(as_uuid=True)), nullable=True),
    Column('primary_location', UUID(as_uuid=True), ForeignKey('location.id'), nullable=True),
    Column('other_locations', ARRAY(UUID(as_uuid=True)), nullable=True),
    Column('cost_center', String(50), nullable=True)
)

applicable_titles = Table(
    'applicable_titles', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('titles', ARRAY(String(128)), nullable=True)
)

applicable_domains = Table(
    'applicable_domains', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('domains', ARRAY(String(128)), nullable=True)
)

specialization_feedback = Table(
    'specialization_feedback', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), ForeignKey("candidate.candidate_id"), nullable=False),
    Column('specialization_id', String(100), nullable=False),
    Column('liked', Boolean, nullable=True),
    Column('rank', String(100), nullable=False),
    Column('feedback', String(100), nullable=False),
    Column('specialization_hash', String(200), nullable=False)
)

candidate_interested_skills = Table(
    'candidate_interested_skills', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), ForeignKey("candidate.candidate_id"), nullable=False),
    Column('skill_name', String(50), nullable=False),
    Column('acquired', Boolean, nullable=True),
    Column('active', Boolean, nullable=True, default=True)
)

skill_feedback = Table(
    'skill_feedback', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), ForeignKey("candidate.candidate_id"), nullable=False),
    Column('skill_name', String(100), nullable=False),
    Column('liked', Boolean, nullable=True),
    Column('rank', String(100), nullable=False),
    Column('feedback', String(100), nullable=False)
)

express_interest_role = Table(
    'express_interest_role', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), ForeignKey("candidate.candidate_id"), nullable=False),
    Column('role_id', UUID(as_uuid=True), ForeignKey('role.id'), nullable=False),
    Column('update_time', DateTime(timezone=True), default=datetime.now(tz), nullable=True),
    Column('active', Boolean, nullable=False)
)

bookmark_career_path = Table(
    'bookmark_career_path', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), ForeignKey("candidate.candidate_id"), nullable=False),
    Column('role_name', String(50), nullable=False),
    Column('role_id', UUID(as_uuid=True), ForeignKey('role.id'), nullable=False)
)

candidate_courses = Table(
    'candidate_courses', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), ForeignKey("candidate.candidate_id"), nullable=False),
    Column('course_id', String(50), nullable=False),
    Column('completed', Boolean, nullable=False),
    Column('skills', ARRAY(String(200)), nullable=True)
)

courses = Table(
    'courses', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('course_id', String(100), nullable=False),
    Column('course_type', String(50), nullable=False),
    Column('image_url', String(200), nullable=False),
    Column('duration', Integer, nullable=True),
    Column('course_name', String(300), nullable=False),
    Column('provider', String(100))
)

certificate_master = Table(
    'certificate_master', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('certificate_id', String(100), nullable=False, unique=False),
    Column('certificate_name', String(300), nullable=False),
    Column('issued_by', String(300), nullable=False),
    Column('certification_url', Text(), nullable=True),
    Column('skills', ARRAY(String(100)), nullable=False),
    Column('effective_date', Date),
    Column('validity', Date),
    Column('activate', Boolean, nullable=True)
)

visa_master = Table(
    'visa_master', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('visa_country', String(100), nullable=False),
    Column('category', String(100), nullable=False),
    Column('visa_type', String(50), nullable=False),
    Column('description', String(1000), nullable=True)
)

candidate_role_skills = Table(
    'candidate_role_skills', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), ForeignKey("candidate.candidate_id"), nullable=False),
    Column('title', String(128), nullable=False),
    Column('role_id', UUID(as_uuid=True), ForeignKey('role.id'), nullable=False),
    Column('skills', ARRAY(String(200)), nullable=True)
)
