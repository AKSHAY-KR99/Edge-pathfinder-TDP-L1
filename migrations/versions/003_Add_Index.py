# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from migrate import *
from sqlalchemy import MetaData, Table, Index


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)

    account_preferences = Table('account_preferences', metadata, autoload=True)
    pf_filters = Table('pf_filters', metadata, autoload=True)
    grade_preferences = Table('grade_preferences', metadata, autoload=True)
    function_preferences = Table('function_preferences', metadata, autoload=True)
    function = Table('function', metadata, autoload=True)
    manager_preferences = Table('manager_preferences', metadata, autoload=True)
    role_preferences = Table('role_preferences', metadata, autoload=True)
    skill_preferences = Table('skill_preferences', metadata, autoload=True)
    title_preferences = Table('title_preferences', metadata, autoload=True)
    role = Table('role', metadata, autoload=True)
    location = Table('location', metadata, autoload=True)
    location_preferences = Table('location_preferences', metadata, autoload=True)
    grade = Table('grade', metadata, autoload=True)
    candidate = Table('candidate', metadata, autoload=True)
    job = Table('job', metadata, autoload=True)
    skill = Table('skill', metadata, autoload=True)
    certificate = Table('certificate', metadata, autoload=True)
    project_candidate = Table('project_candidate', metadata, autoload=True)
    education = Table('education', metadata, autoload=True)
    work_experience = Table('work_experience', metadata, autoload=True)
    visa_details = Table('visa_details', metadata, autoload=True)
    applications = Table('applications', metadata, autoload=True)
    bookmark = Table('bookmark', metadata, autoload=True)
    applicable_titles = Table('applicable_titles', metadata, autoload=True)
    applicable_domains = Table('applicable_domains', metadata, autoload=True)
    candidate_interested_skills = Table('candidate_interested_skills', metadata, autoload=True)
    express_interest_role = Table('express_interest_role', metadata, autoload=True)
    bookmark_career_path = Table('bookmark_career_path', metadata, autoload=True)
    candidate_courses = Table('candidate_courses', metadata, autoload=True)
    user = Table('user_details', metadata, autoload=True)
    project_job = Table('project_job', metadata, autoload=True)
    specialization_skills = Table('specialization_skills', metadata, autoload=True)
    specialization = Table('specialization', metadata, autoload=True)

    Index('account_id_idx', account_preferences.c.account_id).create()
    Index('pref_acc_id_idx', account_preferences.c.preferences_id).create()

    Index('app_id_idx', pf_filters.c.app_id).create()

    Index('pref_grade_id_idx', grade_preferences.c.preferences_id).create()
    Index('grade_id_idx', grade_preferences.c.grade_id).create()

    Index('pref_func_id_idx', function_preferences.c.preferences_id).create()
    Index('function_id_idx', function_preferences.c.function_id).create()

    Index('function_short_name_idx', function.c.short_name).create()

    Index('pref_manager_idx', manager_preferences.c.preferences_id).create()

    Index('pref_role_idx', role_preferences.c.preferences_id).create()

    Index('pref_skill_idx', skill_preferences.c.preferences_id).create()

    Index('pref_title_idx', title_preferences.c.preferences_id).create()

    Index('role_id_idx', role.c.role_id).create()
    Index('role_name_idx', role.c.role_name).create()

    Index('city_idx', location.c.city).create()
    Index('country_idx', location.c.country).create()
    Index('state_idx', location.c.state).create()

    Index('pref_loc_id_idx', location_preferences.c.preferences_id).create()
    Index('grade_code_idx', grade.c.grade_code).create()
    Index('candidate_id_idx', candidate.c.candidate_id).create()

    Index('job_id_idx', job.c.job_id).create()
    Index('skill_candidate_id_idx', skill.c.candidate_id).create()
    Index('certificate_candidate_id_idx', certificate.c.candidate_id).create()

    Index('proj_cand_candidate_id_idx', project_candidate.c.candidate_id).create()
    Index('proj_cand_skills_idx', project_candidate.c.skills).create()

    Index('education_candidate_id_idx', education.c.candidate_id).create()
    Index('work_exp_candidate_id_idx', work_experience.c.candidate_id).create()
    Index('visa_details_candidate_id_idx', visa_details.c.candidate_id).create()

    Index('applications_candidate_id_idx', applications.c.candidate_id).create()
    Index('applications_job_id_idx', applications.c.job_id).create()

    Index('bookmark_candidate_id_idx', bookmark.c.candidate_id).create()
    Index('appl_titles_candidate_id_idx', applicable_titles.c.candidate_id).create()
    Index('appl_domain_candidate_id_idx', applicable_domains.c.candidate_id).create()

    Index('cand_interested_skills_candidate_id_idx', candidate_interested_skills.c.candidate_id).create()
    Index('cand_interested_skills_idx', candidate_interested_skills.c.active).create()

    Index('exp_role_candidate_id_idx', express_interest_role.c.candidate_id).create()
    Index('book_career_path_candidate_id_idx', bookmark_career_path.c.candidate_id).create()
    Index('cand_courses_candidate_id_idx', candidate_courses.c.candidate_id).create()

    Index('username_idx', user.c.username).create()
    Index('active_idx', user.c.active).create()

    Index('proj_job_skills_idx', project_job.c.skills).create()

    Index('specialization_id_idx', specialization_skills.c.specialization_id).create()

    Index('specialization_name_idx', specialization.c.specialization_name).create()
    Index('specialization_active_idx', specialization.c.active).create()
    Index('specialization_candidate_id_idx', specialization.c.candidate_id).create()


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)

    account_preferences = Table('account_preferences', metadata, autoload=True)
    pf_filters = Table('pf_filters', metadata, autoload=True)
    grade_preferences = Table('grade_preferences', metadata, autoload=True)
    function_preferences = Table('function_preferences', metadata, autoload=True)
    function = Table('function', metadata, autoload=True)
    manager_preferences = Table('manager_preferences', metadata, autoload=True)
    role_preferences = Table('role_preferences', metadata, autoload=True)
    skill_preferences = Table('skill_preferences', metadata, autoload=True)
    title_preferences = Table('title_preferences', metadata, autoload=True)
    role = Table('role', metadata, autoload=True)
    location = Table('location', metadata, autoload=True)
    location_preferences = Table('location_preferences', metadata, autoload=True)
    grade = Table('grade', metadata, autoload=True)
    candidate = Table('candidate', metadata, autoload=True)
    job = Table('job', metadata, autoload=True)
    skill = Table('skill', metadata, autoload=True)
    certificate = Table('certificate', metadata, autoload=True)
    project_candidate = Table('project_candidate', metadata, autoload=True)
    education = Table('education', metadata, autoload=True)
    work_experience = Table('work_experience', metadata, autoload=True)
    visa_details = Table('visa_details', metadata, autoload=True)
    applications = Table('applications', metadata, autoload=True)
    bookmark = Table('bookmark', metadata, autoload=True)
    applicable_titles = Table('applicable_titles', metadata, autoload=True)
    applicable_domains = Table('applicable_domains', metadata, autoload=True)
    candidate_interested_skills = Table('candidate_interested_skills', metadata, autoload=True)
    express_interest_role = Table('express_interest_role', metadata, autoload=True)
    bookmark_career_path = Table('bookmark_career_path', metadata, autoload=True)
    candidate_courses = Table('candidate_courses', metadata, autoload=True)
    user = Table('user_details', metadata, autoload=True)
    project_job = Table('project_job', metadata, autoload=True)
    specialization_skills = Table('specialization_skills', metadata, autoload=True)
    specialization = Table('specialization', metadata, autoload=True)

    Index('account_id_idx', account_preferences.c.account_id).drop()
    Index('pref_acc_id_idx', account_preferences.c.preferences_id).drop()

    Index('app_id_idx', pf_filters.c.app_id).drop()

    Index('pref_grade_id_idx', grade_preferences.c.preferences_id).drop()
    Index('grade_id_idx', grade_preferences.c.grade_id).drop()

    Index('pref_func_id_idx', function_preferences.c.preferences_id).drop()
    Index('function_id_idx', function_preferences.c.function_id).drop()

    Index('function_short_name_idx', function.c.short_name).drop()

    Index('pref_manager_idx', manager_preferences.c.preferences_id).drop()

    Index('pref_role_idx', role_preferences.c.preferences_id).drop()

    Index('pref_skill_idx', skill_preferences.c.preferences_id).drop()

    Index('pref_title_idx', title_preferences.c.preferences_id).drop()

    Index('role_id_idx', role.c.role_id).drop()
    Index('role_name_idx', role.c.role_name).drop()

    Index('city_idx', location.c.city).drop()
    Index('country_idx', location.c.country).drop()
    Index('state_idx', location.c.state).drop()

    Index('pref_loc_id_idx', location_preferences.c.preferences_id).drop()
    Index('grade_code_idx', grade.c.grade_code).drop()
    Index('candidate_id_idx', candidate.c.candidate_id).drop()

    Index('job_id_idx', job.c.job_id).drop()
    Index('skill_candidate_id_idx', skill.c.candidate_id).drop()
    Index('certificate_candidate_id_idx', certificate.c.candidate_id).drop()

    Index('proj_cand_candidate_id_idx', project_candidate.c.candidate_id).drop()
    Index('proj_cand_skills_idx', project_candidate.c.skills).drop()

    Index('education_candidate_id_idx', education.c.candidate_id).drop()
    Index('work_exp_candidate_id_idx', work_experience.c.candidate_id).drop()
    Index('visa_details_candidate_id_idx', visa_details.c.candidate_id).drop()

    Index('applications_candidate_id_idx', applications.c.candidate_id).drop()
    Index('applications_job_id_idx', applications.c.job_id).drop()

    Index('bookmark_candidate_id_idx', bookmark.c.candidate_id).drop()
    Index('appl_titles_candidate_id_idx', applicable_titles.c.candidate_id).drop()
    Index('appl_domain_candidate_id_idx', applicable_domains.c.candidate_id).drop()

    Index('cand_interested_skills_candidate_id_idx', candidate_interested_skills.c.candidate_id).drop()
    Index('cand_interested_skills_idx', candidate_interested_skills.c.active).drop()

    Index('exp_role_candidate_id_idx', express_interest_role.c.candidate_id).drop()
    Index('book_career_path_candidate_id_idx', bookmark_career_path.c.candidate_id).drop()
    Index('cand_courses_candidate_id_idx', candidate_courses.c.candidate_id).drop()

    Index('username_idx', user.c.username).drop()
    Index('active_idx', user.c.active).drop()

    Index('proj_job_skills_idx', project_job.c.skills).drop()

    Index('specialization_id_idx', specialization_skills.c.specialization_id).drop()

    Index('specialization_name_idx', specialization.c.specialization_name).drop()
    Index('specialization_active_idx', specialization.c.active).drop()
    Index('specialization_candidate_id_idx', specialization.c.candidate_id).drop()

