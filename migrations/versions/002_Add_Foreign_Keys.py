# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from migrate import ForeignKeyConstraint
from sqlalchemy import MetaData, Table


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)

    candidate = Table('candidate', metadata, autoload=True)
    subsidiary = Table('subsidiary', metadata, autoload=True)
    job_family = Table('job_family', metadata, autoload=True)
    sub_job_family = Table('sub_job_family', metadata, autoload=True)
    career_stream = Table('career_stream', metadata, autoload=True)

    role = Table('role', metadata, autoload=True)
    organisation = Table('organisation', metadata, autoload=True)
    skill = Table('skill', metadata, autoload=True)
    certificate = Table('certificate', metadata, autoload=True)
    project_candidate = Table('project_candidate', metadata, autoload=True)
    project_job = Table('project_job', metadata, autoload=True)

    location = Table('location', metadata, autoload=True)
    grade = Table('grade', metadata, autoload=True)
    sub_grade = Table('sub_grade', metadata, autoload=True)
    preferences = Table('preferences', metadata, autoload=True)
    account = Table('account', metadata, autoload=True)

    account_preferences = Table('account_preferences', metadata, autoload=True)
    function = Table('function', metadata, autoload=True)
    function_preferences = Table('function_preferences', metadata, autoload=True)
    grade_preferences = Table('grade_preferences', metadata, autoload=True)
    location_preferences = Table('location_preferences', metadata, autoload=True)

    manager_preferences = Table('manager_preferences', metadata, autoload=True)
    role_preferences = Table('role_preferences', metadata, autoload=True)
    skill_preferences = Table('skill_preferences', metadata, autoload=True)
    title = Table('title', metadata, autoload=True)
    title_preferences = Table('title_preferences', metadata, autoload=True)

    education = Table('education', metadata, autoload=True)
    work_experience = Table('work_experience', metadata, autoload=True)
    currency = Table('currency', metadata, autoload=True)
    skill_master = Table('skill_master', metadata, autoload=True)
    specialization = Table('specialization', metadata, autoload=True)

    specialization_skills = Table('specialization_skills', metadata, autoload=True)
    visa_details = Table('visa_details', metadata, autoload=True)
    job = Table('job', metadata, autoload=True)
    applications = Table('applications', metadata, autoload=True)
    bookmark = Table('bookmark', metadata, autoload=True)

    pf_filters = Table('pf_filters', metadata, autoload=True)
    domain = Table('domain', metadata, autoload=True)
    practice = Table('practice', metadata, autoload=True)
    express_interest = Table('express_interest', metadata, autoload=True)
    bu = Table('business_unit', metadata, autoload=True)

    job_certificates = Table('job_certificates', metadata, autoload=True)
    job_feedback = Table('job_feedback', metadata, autoload=True)
    department = Table('department', metadata, autoload=True)
    applicable_titles = Table('applicable_titles', metadata, autoload=True)
    applicable_domains = Table('applicable_domains', metadata, autoload=True)

    specialization_feedback = Table('specialization_feedback', metadata, autoload=True)
    candidate_interested_skills = Table('candidate_interested_skills', metadata, autoload=True)
    skill_feedback = Table('skill_feedback', metadata, autoload=True)
    express_interest_role = Table('express_interest_role', metadata, autoload=True)
    bookmark_career_path = Table('bookmark_career_path', metadata, autoload=True)

    candidate_courses = Table('candidate_courses', metadata, autoload=True)
    courses = Table('courses', metadata, autoload=True)
    user = Table('user_details', metadata, autoload=True)
    certificate_master = Table('certificate_master', metadata, autoload=True)
    visa_master = Table('visa_master', metadata, autoload=True)

    ForeignKeyConstraint([candidate.c.subsidiary_id], [subsidiary.c.id]).create()
    ForeignKeyConstraint([candidate.c.role_id], [role.c.id]).create()
    ForeignKeyConstraint([candidate.c.location_id], [location.c.id]).create()
    ForeignKeyConstraint([candidate.c.grade_id], [grade.c.id]).create()

    ForeignKeyConstraint([sub_job_family.c.job_family_id], [job_family.c.id]).create()

    ForeignKeyConstraint([role.c.job_family_id], [job_family.c.id]).create()
    ForeignKeyConstraint([role.c.sub_job_family_id], [sub_job_family.c.id]).create()
    ForeignKeyConstraint([role.c.grade_id], [grade.c.id]).create()
    ForeignKeyConstraint([role.c.sub_grade_id], [sub_grade.c.id]).create()
    ForeignKeyConstraint([role.c.career_stream_id], [career_stream.c.id]).create()

    ForeignKeyConstraint([skill.c.candidate_id], [candidate.c.candidate_id]).create()

    ForeignKeyConstraint([certificate.c.candidate_id], [candidate.c.candidate_id]).create()

    ForeignKeyConstraint([project_candidate.c.candidate_id], [candidate.c.candidate_id]).create()
    ForeignKeyConstraint([project_candidate.c.role_id], [role.c.id]).create()
    ForeignKeyConstraint([project_candidate.c.account_id], [account.c.id]).create()

    ForeignKeyConstraint([project_job.c.subsidiary_id], [subsidiary.c.id]).create()

    ForeignKeyConstraint([sub_grade.c.grade_id], [grade.c.id]).create()

    ForeignKeyConstraint([preferences.c.candidate_id], [candidate.c.candidate_id]).create()

    ForeignKeyConstraint([account_preferences.c.preferences_id], [preferences.c.id]).create()
    ForeignKeyConstraint([account_preferences.c.account_id], [account.c.id]).create()

    ForeignKeyConstraint([function.c.primary_location], [location.c.id]).create()

    ForeignKeyConstraint([function_preferences.c.preferences_id], [preferences.c.id]).create()
    ForeignKeyConstraint([function_preferences.c.function_id], [function.c.id]).create()

    ForeignKeyConstraint([grade_preferences.c.preferences_id], [preferences.c.id]).create()
    ForeignKeyConstraint([grade_preferences.c.grade_id], [grade.c.id]).create()

    ForeignKeyConstraint([location_preferences.c.preferences_id], [preferences.c.id]).create()
    ForeignKeyConstraint([location_preferences.c.location_id], [location.c.id]).create()

    ForeignKeyConstraint([manager_preferences.c.preferences_id], [preferences.c.id]).create()
    ForeignKeyConstraint([manager_preferences.c.manager_id], [candidate.c.candidate_id]).create()

    ForeignKeyConstraint([role_preferences.c.preferences_id], [preferences.c.id]).create()
    ForeignKeyConstraint([role_preferences.c.role_id], [role.c.id]).create()

    ForeignKeyConstraint([skill_preferences.c.preferences_id], [preferences.c.id]).create()

    ForeignKeyConstraint([title_preferences.c.preferences_id], [preferences.c.id]).create()

    ForeignKeyConstraint([education.c.candidate_id], [candidate.c.candidate_id]).create()
    ForeignKeyConstraint([education.c.location_id], [location.c.id]).create()

    ForeignKeyConstraint([work_experience.c.candidate_id], [candidate.c.candidate_id]).create()
    ForeignKeyConstraint([work_experience.c.location], [location.c.id]).create()

    ForeignKeyConstraint([currency.c.function_id], [function.c.id]).create()

    ForeignKeyConstraint([specialization.c.candidate_id], [candidate.c.candidate_id]).create()

    ForeignKeyConstraint([specialization_skills.c.specialization_id], [specialization.c.id]).create()

    ForeignKeyConstraint([visa_details.c.candidate_id], [candidate.c.candidate_id]).create()

    ForeignKeyConstraint([job.c.location_id], [location.c.id]).create()
    ForeignKeyConstraint([job.c.project_id], [project_job.c.id]).create()
    ForeignKeyConstraint([job.c.resource_manager_id], [candidate.c.candidate_id]).create()
    ForeignKeyConstraint([job.c.hiring_manager_id], [candidate.c.candidate_id]).create()
    ForeignKeyConstraint([job.c.grade_id], [grade.c.id]).create()
    ForeignKeyConstraint([job.c.domain_id], [domain.c.id]).create()
    ForeignKeyConstraint([job.c.practice_id], [practice.c.id]).create()
    ForeignKeyConstraint([job.c.function_id], [function.c.id]).create()
    ForeignKeyConstraint([job.c.bu_id], [bu.c.id]).create()
    ForeignKeyConstraint([job.c.role_id], [role.c.id]).create()
    ForeignKeyConstraint([job.c.department_id], [department.c.id]).create()

    ForeignKeyConstraint([department.c.primary_location], [location.c.id]).create()

    ForeignKeyConstraint([specialization_feedback.c.candidate_id], [candidate.c.candidate_id]).create()

    ForeignKeyConstraint([skill_feedback.c.candidate_id], [candidate.c.candidate_id]).create()

    ForeignKeyConstraint([express_interest_role.c.candidate_id], [candidate.c.candidate_id]).create()
    ForeignKeyConstraint([express_interest_role.c.role_id], [role.c.id]).create()

    ForeignKeyConstraint([bookmark_career_path.c.candidate_id], [candidate.c.candidate_id]).create()
    ForeignKeyConstraint([bookmark_career_path.c.role_id], [role.c.id]).create()

    ForeignKeyConstraint([candidate_courses.c.candidate_id], [candidate.c.candidate_id]).create()

    ForeignKeyConstraint([user.c.candidate_id], [candidate.c.candidate_id]).create()


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)

    candidate = Table('candidate', metadata, autoload=True)
    subsidiary = Table('subsidiary', metadata, autoload=True)
    job_family = Table('job_family', metadata, autoload=True)
    sub_job_family = Table('sub_job_family', metadata, autoload=True)
    career_stream = Table('career_stream', metadata, autoload=True)

    role = Table('role', metadata, autoload=True)
    organisation = Table('organisation', metadata, autoload=True)
    skill = Table('skill', metadata, autoload=True)
    certificate = Table('certificate', metadata, autoload=True)
    project_candidate = Table('project_candidate', metadata, autoload=True)
    project_job = Table('project_job', metadata, autoload=True)

    location = Table('location', metadata, autoload=True)
    grade = Table('grade', metadata, autoload=True)
    sub_grade = Table('sub_grade', metadata, autoload=True)
    preferences = Table('preferences', metadata, autoload=True)
    account = Table('account', metadata, autoload=True)

    account_preferences = Table('account_preferences', metadata, autoload=True)
    function = Table('function', metadata, autoload=True)
    function_preferences = Table('function_preferences', metadata, autoload=True)
    grade_preferences = Table('grade_preferences', metadata, autoload=True)
    location_preferences = Table('location_preferences', metadata, autoload=True)

    manager_preferences = Table('manager_preferences', metadata, autoload=True)
    role_preferences = Table('role_preferences', metadata, autoload=True)
    skill_preferences = Table('skill_preferences', metadata, autoload=True)
    title = Table('title', metadata, autoload=True)
    title_preferences = Table('title_preferences', metadata, autoload=True)

    education = Table('education', metadata, autoload=True)
    work_experience = Table('work_experience', metadata, autoload=True)
    currency = Table('currency', metadata, autoload=True)
    skill_master = Table('skill_master', metadata, autoload=True)
    specialization = Table('specialization', metadata, autoload=True)

    specialization_skills = Table('specialization_skills', metadata, autoload=True)
    visa_details = Table('visa_details', metadata, autoload=True)
    job = Table('job', metadata, autoload=True)
    applications = Table('applications', metadata, autoload=True)
    bookmark = Table('bookmark', metadata, autoload=True)

    pf_filters = Table('pf_filters', metadata, autoload=True)
    domain = Table('domain', metadata, autoload=True)
    practice = Table('practice', metadata, autoload=True)
    express_interest = Table('express_interest', metadata, autoload=True)
    bu = Table('business_unit', metadata, autoload=True)

    job_certificates = Table('job_certificates', metadata, autoload=True)
    job_feedback = Table('job_feedback', metadata, autoload=True)
    department = Table('department', metadata, autoload=True)
    applicable_titles = Table('applicable_titles', metadata, autoload=True)
    applicable_domains = Table('applicable_domains', metadata, autoload=True)

    specialization_feedback = Table('specialization_feedback', metadata, autoload=True)
    candidate_interested_skills = Table('candidate_interested_skills', metadata, autoload=True)
    skill_feedback = Table('skill_feedback', metadata, autoload=True)
    express_interest_role = Table('express_interest_role', metadata, autoload=True)
    bookmark_career_path = Table('bookmark_career_path', metadata, autoload=True)

    candidate_courses = Table('candidate_courses', metadata, autoload=True)
    courses = Table('courses', metadata, autoload=True)
    user = Table('user_details', metadata, autoload=True)
    certificate_master = Table('certificate_master', metadata, autoload=True)
    visa_master = Table('visa_master', metadata, autoload=True)

    ForeignKeyConstraint([candidate.c.subsidiary_id], [subsidiary.c.id]).drop()
    ForeignKeyConstraint([candidate.c.role_id], [role.c.id]).drop()
    ForeignKeyConstraint([candidate.c.location_id], [location.c.id]).drop()
    ForeignKeyConstraint([candidate.c.grade_id], [grade.c.id]).drop()

    ForeignKeyConstraint([sub_job_family.c.job_family_id], [job_family.c.id]).drop()

    ForeignKeyConstraint([role.c.job_family_id], [job_family.c.id]).drop()
    ForeignKeyConstraint([role.c.sub_job_family_id], [sub_job_family.c.id]).drop()
    ForeignKeyConstraint([role.c.grade_id], [grade.c.id]).drop()
    ForeignKeyConstraint([role.c.sub_grade_id], [sub_grade.c.id]).drop()
    ForeignKeyConstraint([role.c.career_stream_id], [career_stream.c.id]).drop()

    ForeignKeyConstraint([skill.c.candidate_id], [candidate.c.candidate_id]).drop()

    ForeignKeyConstraint([certificate.c.candidate_id], [candidate.c.candidate_id]).drop()

    ForeignKeyConstraint([project_candidate.c.candidate_id], [candidate.c.candidate_id]).drop()
    ForeignKeyConstraint([project_candidate.c.role_id], [role.c.id]).drop()
    ForeignKeyConstraint([project_candidate.c.account_id], [account.c.id]).drop()

    ForeignKeyConstraint([project_job.c.subsidiary_id], [subsidiary.c.id]).drop()

    ForeignKeyConstraint([sub_grade.c.grade_id], [grade.c.id]).drop()

    ForeignKeyConstraint([preferences.c.candidate_id], [candidate.c.candidate_id]).drop()

    ForeignKeyConstraint([account_preferences.c.preferences_id], [preferences.c.id]).drop()
    ForeignKeyConstraint([account_preferences.c.account_id], [account.c.id]).drop()

    ForeignKeyConstraint([function.c.primary_location], [location.c.id]).drop()

    ForeignKeyConstraint([function_preferences.c.preferences_id], [preferences.c.id]).drop()
    ForeignKeyConstraint([function_preferences.c.function_id], [function.c.id]).drop()

    ForeignKeyConstraint([grade_preferences.c.preferences_id], [preferences.c.id]).drop()
    ForeignKeyConstraint([grade_preferences.c.grade_id], [grade.c.id]).drop()

    ForeignKeyConstraint([location_preferences.c.preferences_id], [preferences.c.id]).drop()
    ForeignKeyConstraint([location_preferences.c.location_id], [location.c.id]).drop()

    ForeignKeyConstraint([manager_preferences.c.preferences_id], [preferences.c.id]).drop()
    ForeignKeyConstraint([manager_preferences.c.manager_id], [candidate.c.candidate_id]).drop()

    ForeignKeyConstraint([role_preferences.c.preferences_id], [preferences.c.id]).drop()
    ForeignKeyConstraint([role_preferences.c.role_id], [role.c.id]).drop()

    ForeignKeyConstraint([skill_preferences.c.preferences_id], [preferences.c.id]).drop()

    ForeignKeyConstraint([title_preferences.c.preferences_id], [preferences.c.id]).drop()

    ForeignKeyConstraint([education.c.candidate_id], [candidate.c.candidate_id]).drop()
    ForeignKeyConstraint([education.c.location_id], [location.c.id]).drop()

    ForeignKeyConstraint([work_experience.c.candidate_id], [candidate.c.candidate_id]).drop()
    ForeignKeyConstraint([work_experience.c.location], [location.c.id]).drop()

    ForeignKeyConstraint([currency.c.function_id], [function.c.id]).drop()

    ForeignKeyConstraint([specialization.c.candidate_id], [candidate.c.candidate_id]).drop()

    ForeignKeyConstraint([specialization_skills.c.specialization_id], [specialization.c.id]).drop()

    ForeignKeyConstraint([visa_details.c.candidate_id], [candidate.c.candidate_id]).drop()

    ForeignKeyConstraint([job.c.location_id], [location.c.id]).drop()
    ForeignKeyConstraint([job.c.project_id], [project_job.c.id]).drop()
    ForeignKeyConstraint([job.c.resource_manager_id], [candidate.c.candidate_id]).drop()
    ForeignKeyConstraint([job.c.hiring_manager_id], [candidate.c.candidate_id]).drop()
    ForeignKeyConstraint([job.c.grade_id], [grade.c.id]).drop()
    ForeignKeyConstraint([job.c.domain_id], [domain.c.id]).drop()
    ForeignKeyConstraint([job.c.practice_id], [practice.c.id]).drop()
    ForeignKeyConstraint([job.c.function_id], [function.c.id]).drop()
    ForeignKeyConstraint([job.c.bu_id], [bu.c.id]).drop()
    ForeignKeyConstraint([job.c.role_id], [role.c.id]).drop()
    ForeignKeyConstraint([job.c.department_id], [department.c.id]).drop()

    ForeignKeyConstraint([department.c.primary_location], [location.c.id]).drop()

    ForeignKeyConstraint([specialization_feedback.c.candidate_id], [candidate.c.candidate_id]).drop()

    ForeignKeyConstraint([skill_feedback.c.candidate_id], [candidate.c.candidate_id]).drop()

    ForeignKeyConstraint([express_interest_role.c.candidate_id], [candidate.c.candidate_id]).drop()
    ForeignKeyConstraint([express_interest_role.c.role_id], [role.c.id]).drop()

    ForeignKeyConstraint([bookmark_career_path.c.candidate_id], [candidate.c.candidate_id]).drop()
    ForeignKeyConstraint([bookmark_career_path.c.role_id], [role.c.id]).drop()

    ForeignKeyConstraint([candidate_courses.c.candidate_id], [candidate.c.candidate_id]).drop()

    ForeignKeyConstraint([user.c.candidate_id], [candidate.c.candidate_id]).drop()
