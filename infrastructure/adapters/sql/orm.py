# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from domain.models.pathfinder import PathfinderJob
from domain.entities.role import Role
from domain.entities.user import User
from domain.entities.skill import Skill
from domain.entities.grade import Grade
from domain.entities.title import Title
from domain.entities.filters import Filters
from domain.entities.account import Account
from domain.entities.practice import Practice
from domain.entities.bu import BusinessUnit
from domain.entities.bookmark import Bookmark
from domain.entities.currency import Currency
from domain.entities.function import Function
from domain.entities.location import Location
from domain.entities.sub_grade import SubGrade
from domain.entities.education import Education
from sqlalchemy.orm import mapper, relationship
from domain.entities.job_family import JobFamily
from domain.entities.subsidiary import Subsidiary
from domain.entities.project_job import ProjectJob
from domain.entities.visa_master import VisaMaster
from domain.entities.certificate import Certificate
from domain.entities.job_feedback import JobFeedback
from domain.entities.skill_master import SkillMaster
from domain.entities.visa_details import VisaDetails
from domain.entities.organisation import Organisation
from domain.entities.applications import Applications
from domain.entities.career_stream import CareerStream
from domain.entities.sub_job_family import SubJobFamily
from domain.entities.skill_feedback import SkillFeedback
from domain.models.pathfinder import PathfinderCandidate
from domain.entities.specialization import Specialization
from domain.entities.work_experience import WorkExperience
from domain.entities.role_preferences import RolePreferences
from domain.entities.express_interest import ExpressInterest
from domain.entities.project_candidate import ProjectCandidate
from domain.entities.grade_preferences import GradePreferences
from domain.entities.skill_preferences import SkillPreferences
from domain.entities.title_preferences import TitlePreferences
from domain.entities.candidate_courses import CandidateCourses
from domain.entities.manager_preferences import ManagerPreferences
from domain.entities.account_preferences import AccountPreferences
from domain.entities.bookmark_career_path import BookmarkCareerPath
from domain.models.pathfinder import PathfinderCandidatePreferences
from domain.entities.function_preferences import FunctionPreferences
from domain.entities.location_preferences import LocationPreferences
from domain.entities.express_interest_role import ExpressInterestRole
from domain.entities.candidate_role_skills import CandidateRoleSkills
from domain.entities.specialization_skills import SpecializationSkills
from domain.entities.specialization_feedback import SpecializationFeedback
from domain.entities.candidate_applicable_title import CandidateApplicableTitle
from domain.entities.candidate_applicable_domain import CandidateApplicableDomain
from domain.entities.candidate_interested_skills import CandidateInterestedSkills
from domain.entities.certificate_master import CertificateMaster
from infrastructure.adapters.sql.tables.tables import candidate, subsidiary, skill, location, role, certificate, \
    project_candidate, project_job, education, work_experience, grade, sub_grade, job_family, sub_job_family, \
    preferences, \
    account, account_preferences, function, currency, organisation, function_preferences, grade_preferences, \
    role_preferences, location_preferences, manager_preferences, skill_preferences, title_preferences, skill_master, \
    title, specialization, specialization_skills, visa_details, job, applications, bookmark, pf_filters, \
    express_interest, bu, job_feedback, applicable_titles, applicable_domains, specialization_feedback, \
    candidate_interested_skills, skill_feedback, express_interest_role, bookmark_career_path, candidate_courses, \
    career_stream, certificate_master, visa_master, candidate_role_skills, global_user, practice


def start_pathfinder_mappers():
    candidate_mapper = mapper(PathfinderCandidate, candidate, properties={
        'subsidiary': relationship(Subsidiary, backref="candidate"),
        'skills': relationship(Skill, lazy='select'),
        'location': relationship(Location, backref='candidate', lazy='select'),
        'role': relationship(Role, backref='candidate', lazy='select'),
        'certificates': relationship(Certificate, backref='candidate', lazy='select')
    })
    skills_mapper = mapper(Skill, skill)
    certificate_mapper = mapper(Certificate, certificate)
    project_candidate_mapper = mapper(ProjectCandidate, project_candidate)
    education_mapper = mapper(Education, education)
    work_experience_mapper = mapper(WorkExperience, work_experience)
    visa_details_mapper = mapper(VisaDetails, visa_details)
    preferences_mapper = mapper(PathfinderCandidatePreferences, preferences, properties={
        'accounts': relationship(AccountPreferences, cascade='all,delete,delete-orphan', backref='account_preference'),
        'functions': relationship(FunctionPreferences, cascade='all,delete,delete-orphan',
                                  backref='function_preference'),
        'grades': relationship(GradePreferences, cascade='all,delete,delete-orphan', backref='grade_preference'),
        'locations': relationship(LocationPreferences, cascade='all,delete,delete-orphan',
                                  backref='location_preference'),
        'managers': relationship(ManagerPreferences, cascade='all,delete,delete-orphan', backref='manager_preference'),
        'skills': relationship(SkillPreferences, cascade='all,delete,delete-orphan', backref='skill_preference'),
        'roles': relationship(RolePreferences, cascade='all,delete,delete-orphan', backref='role_preference'),
        'titles': relationship(TitlePreferences, cascade='all,delete,delete-orphan', backref='title_preference')
    })
    account_preferences_mapper = mapper(AccountPreferences, account_preferences, properties={
        'account': relationship(Account)
    })
    function_preferences_mapper = mapper(FunctionPreferences, function_preferences, properties={
        'function': relationship(Function)
    })
    grade_preferences_mapper = mapper(GradePreferences, grade_preferences, properties={
        'grade': relationship(Grade)
    })
    location_preferences_mapper = mapper(LocationPreferences, location_preferences, properties={
        'location': relationship(Location)
    })
    manager_preferences_mapper = mapper(ManagerPreferences, manager_preferences, properties={
        'manager': relationship(PathfinderCandidate)
    })
    role_preferences_mapper = mapper(RolePreferences, role_preferences, properties={
        'role': relationship(Role)
    })
    skill_preferences_mapper = mapper(SkillPreferences, skill_preferences)
    title_preferences_mapper = mapper(TitlePreferences, title_preferences)
    specialization_mapper = mapper(Specialization, specialization, properties={
        'skills': relationship(SpecializationSkills, cascade='all,delete,delete-orphan', backref='specialization')
    })
    specialization_skills_mapper = mapper(SpecializationSkills, specialization_skills)
    pathfinder_job_mapper = mapper(PathfinderJob, job)
    project_mapper = mapper(ProjectJob, project_job, properties={
        'jobs': relationship(PathfinderJob, cascade='all,delete,delete-orphan', backref='job')
    })
    applications_mapper = mapper(Applications, applications)
    bookmark_mapper = mapper(Bookmark, bookmark)
    pf_filters_mapper = mapper(Filters, pf_filters)
    interest_mapper = mapper(ExpressInterest, express_interest)
    job_feedback_mapper = mapper(JobFeedback, job_feedback)
    applicable_titles_mapper = mapper(CandidateApplicableTitle, applicable_titles)
    applicable_domains_mapper = mapper(CandidateApplicableDomain, applicable_domains)
    specialization_feedback_mapper = mapper(SpecializationFeedback, specialization_feedback)
    candidate_interested_skills_mapper = mapper(CandidateInterestedSkills, candidate_interested_skills)
    skill_feedback_mapper = mapper(SkillFeedback, skill_feedback)
    express_interest_role_mapper = mapper(ExpressInterestRole, express_interest_role)
    bookmark_career_path_mapper = mapper(BookmarkCareerPath, bookmark_career_path)
    candidate_courses_mapper = mapper(CandidateCourses, candidate_courses)
    candidate_role_skills_mapper = mapper(CandidateRoleSkills, candidate_role_skills)


def start_masters_mappers():
    subsidiary_mapper = mapper(Subsidiary, subsidiary)
    location_mapper = mapper(Location, location, properties={
        'employees': relationship(PathfinderCandidate, lazy='dynamic')
    })
    role_mapper = mapper(Role, role)
    grade_mapper = mapper(Grade, grade, properties={
        'sub_grade': relationship(SubGrade, cascade='all,delete,delete-orphan', backref='grade')
        # The cascade property ensures that, the data updated
    })
    sub_grade_mapper = mapper(SubGrade, sub_grade)
    job_family_mapper = mapper(JobFamily, job_family, properties={
        'sub_family': relationship(SubJobFamily, cascade='all,delete,delete-orphan', backref='job_family')
    })
    sub_job_family_mapper = mapper(SubJobFamily, sub_job_family)
    account_mapper = mapper(Account, account)
    practice_mapper = mapper(Practice, practice)
    currency_mapper = mapper(Currency, currency)
    function_mapper = mapper(Function, function, properties={
        'default_currency': relationship(Currency, cascade='all,delete,delete-orphan'),
        'other_currencies': relationship(Currency, cascade='all,delete,delete-orphan')
    })
    organisation_mapper = mapper(Organisation, organisation)
    skill_master_mapper = mapper(SkillMaster, skill_master)
    title_mapper = mapper(Title, title)
    bu_mapper = mapper(BusinessUnit, bu)
    career_stream_mapper = mapper(CareerStream, career_stream)
    certificate_master_mapper = mapper(CertificateMaster, certificate_master)
    visa_master_mapper = mapper(VisaMaster, visa_master)


def start_auth_mappers():
    user_mapper = mapper(User, global_user)
