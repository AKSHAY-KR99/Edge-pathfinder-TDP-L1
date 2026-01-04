# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import pytz
from migrate import *
from uuid import uuid4
from datetime import datetime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import (
    MetaData, Table, Column, Integer, String, Date,
    Text, ARRAY, Boolean, DateTime
)

tz = pytz.timezone('Asia/Kolkata')

metadata = MetaData()

candidate = Table(
    'candidate', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), unique=True, nullable=False),
    Column('first_name', String(50), nullable=False),
    Column('last_name', String(50), nullable=False),
    Column('email', String(50), nullable=False),
    Column('title', String(100), nullable=True),
    Column('date_of_joining', Date, nullable=True),
    Column('subsidiary_id', UUID(as_uuid=True), nullable=True),
    Column('role_id', UUID(as_uuid=True), nullable=True),
    Column('location_id', UUID(as_uuid=True), nullable=True),
    Column('function', String(100), nullable=True),
    Column('line_manager_id', String(50), nullable=True),
    Column('picture_url', Text, nullable=True),
    Column('resume_url', Text, nullable=True),
    Column('grade_id', UUID(as_uuid=True), nullable=False),
    Column('linkedin', String(300), nullable=True),
    Column('twitter', String(300), nullable=True),
    Column('stackoverflow', String(300), nullable=True),
    Column('github', String(300), nullable=True),
    Column('new_user', Boolean, nullable=False),
    Column('resume_ext', String(10), nullable=True),
    Column('total_exp', Integer, nullable=True),
    Column('applying_jobs', Boolean, nullable=True),
    Column('resume_size', String(50), nullable=True),
    Column('resume_uploaded_name', String(100), nullable=True),
    Column('resume_uploaded_date', DateTime, nullable=True),
    Column('employment_type', String(100), nullable=True),
    Column('update_time', DateTime(timezone=True), nullable=False, default=datetime.now(tz))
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
    Column('job_family_id', UUID(as_uuid=True), nullable=False)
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
    Column('job_family_id', UUID(as_uuid=True), nullable=True),
    Column('sub_job_family_id', UUID(as_uuid=True), nullable=True),
    Column('grade_id', UUID(as_uuid=True), nullable=True),
    Column('sub_grade_id', UUID(as_uuid=True), nullable=True),
    Column('career_stream_id', UUID(as_uuid=True), nullable=True),
    Column('job_titles', ARRAY(String(128)), nullable=True),
    Column('role_description', String(5000), nullable=True)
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
    Column('candidate_id', String(50), nullable=True),
    Column('proficiency', String(50), nullable=False),
    Column('experience_in_years', Integer, nullable=True),
    Column('experience_in_months', Integer, nullable=True),
    Column('last_used_month', Integer),
    Column('last_used_year', Integer)
)

certificate = Table(
    'certificate', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('title', String(128), nullable=False),
    Column('certificate_id', String(128), nullable=False, unique=True),
    Column('skills', ARRAY(String(128))),
    Column('certificate_url', Text()),
    Column('image_url', Text()),
    Column('valid_from', Date),
    Column('valid_to', Date),
    Column('issued_by', String(200)),
    Column('candidate_id', String(50), nullable=False),
    Column('expires', Boolean, default=False),
    Column('file_name', String(200), nullable=True)
)

project_candidate = Table(
    'project_candidate', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('project_name', String(100), nullable=False),
    Column('project_id', String(50), nullable=False),
    Column('assignment_start_date', Date, nullable=True),
    Column('assignment_end_date', Date, nullable=True),
    Column('responsibilities', Text(), nullable=True),
    Column('is_current_employee', Boolean, nullable=True),
    Column('skills', ARRAY(String(128))),
    Column('role_id', UUID(as_uuid=True), nullable=True),
    Column('account_id', UUID(as_uuid=True), nullable=True),
    Column('allocation_percentage', Integer, nullable=True),
    Column('members', ARRAY(String(128)), nullable=True),
    Column('parsed_role_name', String(200), nullable=True)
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
    Column('account_id', UUID(as_uuid=True), nullable=True),
    Column('subsidiary_id', UUID(as_uuid=True), nullable=True),
    Column('skills', ARRAY(String(128)), nullable=True),
)

location = Table(
    'location', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('city', String(255), nullable=False, index=True),
    Column('country', String(255), nullable=False, index=True),
    Column('state', String(255), nullable=False, index=True),
    Column('post_code', String(50), nullable=True),
    Column('time_zone', String(100), nullable=True)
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
    Column('grade_id', UUID(as_uuid=True), nullable=False, unique=False),
    Column('sub_grade_code', String(50), nullable=False),
    Column('sub_grade_description', String(50), nullable=False),
    Column('level', Integer, nullable=True)
)

preferences = Table(
    'preferences', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False, unique=True),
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
    Column('preferences_id', UUID(as_uuid=True), nullable=False),
    Column('account_id', UUID(as_uuid=True), nullable=False)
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
    Column('primary_location', UUID(as_uuid=True), nullable=True),
    Column('other_locations', ARRAY(UUID(as_uuid=True)), nullable=True),
    Column('cost_center', String(50), nullable=True)
)

function_preferences = Table(
    'function_preferences', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('preferences_id', UUID(as_uuid=True), nullable=False),
    Column('function_id', UUID(as_uuid=True), nullable=False)
)

grade_preferences = Table(
    'grade_preferences', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('preferences_id', UUID(as_uuid=True), nullable=False),
    Column('grade_id', UUID(as_uuid=True), nullable=False)
)

location_preferences = Table(
    'location_preferences', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('preferences_id', UUID(as_uuid=True), nullable=False),
    Column('location_id', UUID(as_uuid=True), nullable=False)
)

manager_preferences = Table(
    'manager_preferences', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('preferences_id', UUID(as_uuid=True), nullable=False),
    Column('manager_id', String(50), nullable=False)
)

role_preferences = Table(
    'role_preferences', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('preferences_id', UUID(as_uuid=True), nullable=False),
    Column('role_id', UUID(as_uuid=True), nullable=False)
)

skill_preferences = Table(
    'skill_preferences', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('preferences_id', UUID(as_uuid=True), nullable=False),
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
    Column('preferences_id', UUID(as_uuid=True), nullable=False),
    Column('title', String(200), nullable=False)
)

education = Table(
    'education', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('institute', String(255), nullable=False),
    Column('course', String(255), nullable=False),
    Column('start_date', Date, nullable=True),
    Column('end_date', Date, nullable=True),
    Column('location_id', UUID(as_uuid=True), nullable=True),
    Column('score', String(50), nullable=True),
    Column('studying', Boolean, nullable=True)
)

work_experience = Table(
    'work_experience', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('title', String(100), nullable=False),
    Column('start_date', Date, nullable=True),
    Column('end_date', Date, nullable=True),
    Column('company', String(100), nullable=False),
    Column('employment_type', String(100), nullable=False),
    Column('location', UUID(as_uuid=True), nullable=True),
    Column('responsibilities', String(1500), nullable=True)
)

currency = Table(
    'currency', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('currency_name', String(50), nullable=False),
    Column('value', Integer, nullable=False),
    Column('function_id', UUID(as_uuid=True), nullable=True)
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
    Column('candidate_id', String(50), nullable=False),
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
    Column('specialization_id', UUID(as_uuid=True), nullable=False)
)

visa_details = Table(
    'visa_details', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('visa_type', String(100), nullable=False),
    Column('country', String(100), nullable=False),
    Column('valid_from', Date, nullable=True),
    Column('valid_till', Date, nullable=True)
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
    Column('location_id', UUID(as_uuid=True), nullable=True),
    Column('account_id', UUID(as_uuid=True), nullable=True),
    Column('project_id', UUID(as_uuid=True), nullable=False),
    Column('resource_manager_id', String(50), nullable=True),
    Column('hiring_manager_id', String(50), nullable=True),
    Column('open_positions', Integer, nullable=False),
    Column('education_qualification', String(200), nullable=True),
    Column('grade_id', UUID(as_uuid=True), nullable=False),
    Column('experience_upper', Integer, nullable=True),
    Column('experience_lower', Integer, nullable=True),
    Column('domain_id', UUID(as_uuid=True), nullable=True),
    Column('shift', String(100), nullable=True),
    Column('practice_id', UUID(as_uuid=True), nullable=True),
    Column('function_id', UUID(as_uuid=True), nullable=True),
    Column('bu_id', UUID(as_uuid=True), nullable=True),
    Column('role_id', UUID(as_uuid=True), nullable=True),
    Column('department_id', UUID(as_uuid=True), nullable=True),
    Column('external_job_code', String(100), nullable=True),
    Column('hot_job', Boolean, nullable=True),
    Column('position_start_date', Date, nullable=True),
    Column('primary_skills', ARRAY(String(255)), nullable=True),
    Column('secondary_skills', ARRAY(String(255)), nullable=True),
    Column('update_time', DateTime(timezone=True), nullable=False, default=datetime.now(tz))
)

applications = Table(
    'applications', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('job_id', String(100), nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('application_status', String(50), nullable=True),
    Column('rejection_reason', String(100), nullable=True),
    Column('applied_on', DateTime(timezone=True), default=datetime.now(tz))
)

bookmark = Table(
    'bookmark', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('job_id', String(100), nullable=False),
    Column('update_time', DateTime(timezone=True), default=datetime.now(tz), nullable=True)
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
    Column('job_id', String(100), nullable=False)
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
    Column('primary_location', UUID(as_uuid=True), nullable=True),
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
    Column('candidate_id', String(50), nullable=False),
    Column('specialization_id', String(100), nullable=False),
    Column('liked', Boolean, nullable=True),
    Column('rank', String(100), nullable=False),
    Column('feedback', String(100), nullable=False),
    Column('specialization_hash', String(200), nullable=False)
)

candidate_interested_skills = Table(
    'candidate_interested_skills', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('skill_name', String(50), nullable=False),
    Column('acquired', Boolean, nullable=True),
    Column('active', Boolean, nullable=True, default=True)
)

skill_feedback = Table(
    'skill_feedback', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('skill_name', String(100), nullable=False),
    Column('liked', Boolean, nullable=True),
    Column('rank', String(100), nullable=False),
    Column('feedback', String(100), nullable=False)
)

express_interest_role = Table(
    'express_interest_role', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('role_id', UUID(as_uuid=True), nullable=False),
    Column('update_time', DateTime(timezone=True), default=datetime.now(tz), nullable=True),
    Column('active', Boolean, nullable=False)
)

bookmark_career_path = Table(
    'bookmark_career_path', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False),
    Column('role_name', String(50), nullable=False),
    Column('role_id', UUID(as_uuid=True), nullable=False)
)

candidate_courses = Table(
    'candidate_courses', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('candidate_id', String(50), nullable=False),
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
    Column('course_name', String(300), nullable=False)
)

user = Table(
    'user_details', metadata,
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

certificate_master = Table(
    'certificate_master', metadata,
    Column('id', UUID(as_uuid=True), primary_key=True, default=uuid4, nullable=False),
    Column('certificate_id', String(100), nullable=False, unique=True),
    Column('certificate_name', String(300), nullable=False),
    Column('issued_by', String(300), nullable=False),
    Column('certification_url', String(200), nullable=False),
    Column('skills', ARRAY(String(100)), nullable=True),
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


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata.bind = migrate_engine
    candidate.create()
    subsidiary.create()
    job_family.create()
    sub_job_family.create()
    career_stream.create()
    role.create()
    organisation.create()
    skill.create()
    certificate.create()
    project_candidate.create()
    project_job.create()
    location.create()
    grade.create()
    sub_grade.create()
    preferences.create()
    account.create()
    account_preferences.create()
    function.create()
    function_preferences.create()
    grade_preferences.create()
    location_preferences.create()
    manager_preferences.create()
    role_preferences.create()
    skill_preferences.create()
    title.create()
    title_preferences.create()
    education.create()
    work_experience.create()
    currency.create()
    skill_master.create()
    specialization.create()
    specialization_skills.create()
    visa_details.create()
    job.create()
    applications.create()
    bookmark.create()
    pf_filters.create()
    domain.create()
    practice.create()
    express_interest.create()
    bu.create()
    job_certificates.create()
    job_feedback.create()
    department.create()
    applicable_titles.create()
    applicable_domains.create()
    specialization_feedback.create()
    candidate_interested_skills.create()
    skill_feedback.create()
    express_interest_role.create()
    bookmark_career_path.create()
    candidate_courses.create()
    courses.create()
    user.create()
    certificate_master.create()
    visa_master.create()


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata.bind = migrate_engine
    candidate.drop()
    subsidiary.drop()
    job_family.drop()
    sub_job_family.drop()
    career_stream.drop()
    role.drop()
    organisation.drop()
    skill.drop()
    certificate.drop()
    project_candidate.drop()
    project_job.drop()
    location.drop()
    grade.drop()
    sub_grade.drop()
    preferences.drop()
    account.drop()
    account_preferences.drop()
    function.drop()
    function_preferences.drop()
    grade_preferences.drop()
    location_preferences.drop()
    manager_preferences.drop()
    role_preferences.drop()
    skill_preferences.drop()
    title.drop()
    title_preferences.drop()
    education.drop()
    work_experience.drop()
    currency.drop()
    skill_master.drop()
    specialization.drop()
    specialization_skills.drop()
    visa_details.drop()
    job.drop()
    applications.drop()
    bookmark.drop()
    pf_filters.drop()
    domain.drop()
    practice.drop()
    express_interest.drop()
    bu.drop()
    job_certificates.drop()
    job_feedback.drop()
    department.drop()
    applicable_titles.drop()
    applicable_domains.drop()
    specialization_feedback.drop()
    candidate_interested_skills.drop()
    skill_feedback.drop()
    express_interest_role.drop()
    bookmark_career_path.drop()
    candidate_courses.drop()
    courses.drop()
    user.drop()
    certificate_master.drop()
    visa_master.drop()
