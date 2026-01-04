# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import abc
from domain.entities.user import User
from domain.entities.skill import Skill, DeleteCandidateSkill
from domain.entities.bookmark import Bookmark
from domain.entities.education import Education, DeleteCandidateEducation
from domain.entities.project_job import ProjectJob
from domain.models.pathfinder import PathfinderJob
from domain.entities.certificate import Certificate, DeleteCandidateCert
from domain.entities.job_feedback import JobFeedback
from domain.entities.visa_details import VisaDetails, DeleteCandidateVisa
from domain.entities.applications import Applications
from domain.entities.skill_feedback import SkillFeedback
from domain.models.pathfinder import PathfinderCandidate
from domain.entities.specialization import Specialization
from domain.entities.social_profiles import SocialProfiles
from domain.entities.work_experience import WorkExperience, DeleteCandidateWorkExp
from domain.entities.express_interest import ExpressInterest
from domain.entities.project_candidate import ProjectCandidate, DeleteCandidateProject
from domain.entities.candidate_courses import CandidateCourses
from domain.entities.bookmark_career_path import BookmarkCareerPath
from domain.models.pathfinder import PathfinderCandidatePreferences
from domain.entities.express_interest_role import ExpressInterestRole
from domain.entities.candidate_role_skills import CandidateRoleSkills
from domain.entities.specialization_skills import SpecializationSkills
from domain.entities.specialization_feedback import SpecializationFeedback
from domain.entities.candidate_applicable_title import CandidateApplicableTitle
from domain.entities.candidate_applicable_domain import CandidateApplicableDomain
from domain.entities.candidate_interested_skills import CandidateInterestedSkills


class PathfinderRepository(abc.ABC):
    """
    self.seen.add(<some_instance>): This is used so that if event is there of type PathfinderEvent,
    then it can bee added to queue in message bus handler
    """

    def __init__(self):
        self.seen = set()

    def insert_candidate(self, pathfinder: PathfinderCandidate):
        self.seen.add(pathfinder)
        return self._insert_candidate(pathfinder)

    def update_profile_timestamp(self, candidate_id: str):
        return self._update_profile_timestamp(candidate_id)

    def update_candidate_by_id(self, candidate_id: str, pathfinder: PathfinderCandidate):
        self.seen.add(pathfinder)
        return self._update_candidate_by_id(candidate_id, pathfinder)

    def delete_candidate(self, candidate_id: str):
        return self._delete_candidate_by_id(candidate_id)

    def upsert_job(self, pathfinder_job: PathfinderJob):
        self.seen.add(pathfinder_job)
        return self._upsert_job(pathfinder_job)

    def delete_job(self, job_id: str):
        return self._delete_job(job_id)

    def upsert_skill(self, skill: Skill):
        self.seen.add(skill)
        return self._upsert_skill(skill)

    def update_skill(self, skill_id: str, skill: Skill):
        self.seen.add(skill)
        return self._update_skill(skill_id, skill)

    def delete_skill(self, skill_id: str):
        return self._delete_skill(skill_id)

    def upsert_applications(self, applications: Applications):
        return self._upsert_applications(applications)

    def add_applications(self, applications: Applications):
        return self._add_applications(applications)

    def withdraw_applications(self, applications: Applications):
        return self._withdraw_applications(applications)

    def upsert_candidate_project(self, project_candidate: ProjectCandidate):
        self.seen.add(project_candidate)
        return self._upsert_candidate_project(project_candidate)

    def update_candidate_project(self, project_id: str, project_candidate: ProjectCandidate):
        self.seen.add(project_candidate)
        return self._update_candidate_project(project_id, project_candidate)

    def upsert_candidate_certificate(self, certificate: Certificate):
        self.seen.add(certificate)
        return self._upsert_candidate_certificate(certificate)

    def update_candidate_certificate(self, certificate_id: str, certificate: Certificate):
        self.seen.add(certificate)
        return self._update_candidate_certificate(certificate_id, certificate)

    def delete_candidate_certificate(self, certificate_id: str):
        return self._delete_candidate_certificate(certificate_id)

    def upsert_education(self, education: Education):
        self.seen.add(education)
        return self._upsert_education(education)

    def update_education(self, education_id: str, education: Education):
        self.seen.add(education)
        return self._update_education(education_id, education)

    def upsert_work_experience(self, work_experience: WorkExperience):
        self.seen.add(work_experience)
        return self._upsert_work_experience(work_experience)

    def update_work_experience(self, candidate_id: str, work_experience: WorkExperience):
        self.seen.add(work_experience)
        return self._update_work_experience(candidate_id, work_experience)

    def upsert_preferences(self,preferences: PathfinderCandidatePreferences):
        self.seen.add(preferences)
        return self._upsert_preferences(preferences)

    def create_specialization(self, specialization: Specialization, specialization_skills: SpecializationSkills):
        return self._create_specialization(specialization, specialization_skills)

    def update_specialization(self, specialization_id: str, specialization: Specialization,
                              specialization_skills: SpecializationSkills):
        return self._update_specialization(specialization_id, specialization, specialization_skills)

    def upsert_visa_details(self, visa_details: VisaDetails):
        self.seen.add(visa_details)
        return self._upsert_visa_details(visa_details)

    def delete_candidate_visa(self, delete_candidate_visa: DeleteCandidateVisa):
        self.seen.add(delete_candidate_visa)
        return self._delete_candidate_visa(delete_candidate_visa)

    def delete_candidate_cert(self, delete_candidate_cert: DeleteCandidateCert):
        self.seen.add(delete_candidate_cert)
        return self._delete_candidate_cert(delete_candidate_cert)

    def delete_candidate_education(self, delete_candidate_education: DeleteCandidateEducation):
        self.seen.add(delete_candidate_education)
        return self._delete_candidate_education(delete_candidate_education)

    def delete_candidate_project(self, delete_candidate_project: DeleteCandidateProject):
        self.seen.add(delete_candidate_project)
        return self._delete_candidate_project(delete_candidate_project)

    def delete_candidate_skill(self, delete_candidate_skill: DeleteCandidateSkill):
        self.seen.add(delete_candidate_skill)
        return self._delete_candidate_skill(delete_candidate_skill)

    def delete_candidate_work_exp(self, delete_candidate_work_exp: DeleteCandidateWorkExp):
        self.seen.add(delete_candidate_work_exp)
        return self._delete_candidate_work_exp(delete_candidate_work_exp)

    def update_visa_details(self, candidate_id: str, visa_details: VisaDetails):
        self.seen.add(visa_details)
        return self._update_visa_details(candidate_id, visa_details)

    def create_bookmark(self, bookmark: Bookmark):
        return self._create_bookmark(bookmark)

    def express_interest(self, interest: ExpressInterest):
        return self._express_interest(interest)

    def add_job_feedback(self, job_feedback: JobFeedback):
        return self._add_job_feedback(job_feedback)

    def update_candidate_onboarding_status(self, candidate_id: str, new_user: bool):
        return self._update_candidate_onboarding_status(candidate_id, new_user)

    def update_social_profiles(self, social_profiles: SocialProfiles):
        return self._update_social_profiles(social_profiles)

    def upsert_applicable_titles(self, applicable_titles: CandidateApplicableTitle):
        self.seen.add(applicable_titles)
        return self._upsert_candidate_applicable_titles(applicable_titles)

    def upsert_applicable_domains(self, applicable_domains: CandidateApplicableDomain):
        self.seen.add(applicable_domains)
        return self._upsert_candidate_applicable_domains(applicable_domains)

    def create_specialization_feedback(self, specialization_feedback: SpecializationFeedback):
        return self._create_specialization_feedback(specialization_feedback)

    def add_candidate_interested_skills(self, interested_skills: CandidateInterestedSkills):
        return self._add_candidate_interested_skills(interested_skills)

    def add_skill_feedback(self, skill_feedback: SkillFeedback):
        return self._add_skill_feedback(skill_feedback)

    def revoke_specialization_interest(self, candidate_id: str, specialization_id: str):
        return self._revoke_specialization_interest(candidate_id, specialization_id)

    def revoke_skill_interest(self, candidate_id: str, id: str):
        return self._revoke_skill_interest(candidate_id, id)

    def express_interest_role(self, express_interest: ExpressInterestRole):
        return self._express_interest_role(express_interest)

    def bookmark_career_path(self, bookmark_careerpath: BookmarkCareerPath):
        return self._bookmark_careerpath(bookmark_careerpath)
    
    def delete_bookmark_career_path(self, career_path_id: str):
        return self._delete_bookmark_careerpath(career_path_id)

    def delete_education(self, education_id: str):
        return self._delete_education(education_id)

    def delete_work_experience(self, work_experience_id: str):
        return self._delete_work_experience(work_experience_id)

    def delete_visa_details(self, visa_id: str):
        return self._delete_visa_details(visa_id)

    def delete_bookmark(self, job_id: str):
        return self._delete_bookmark(job_id)

    def revoke_interest_in_career_path(self, candidate_id: str, role_id: str):
        return self._revoke_interest_in_career_path(candidate_id, role_id)

    def add_interested_course(self, candidate_course: CandidateCourses):
        return self._add_interested_course(candidate_course)

    def mark_course_completed(self, candidate_id: str, course_id: str):
        return self._mark_course_completed(candidate_id, course_id)

    def upsert_course_skills(self, candidate_id: str, course_id: str, skill: str):
        return self._add_course_skills(candidate_id, course_id, skill)

    def delete_course_skills(self, candidate_id: str, course_id: str, skill: str):
        return self._delete_course_skills(candidate_id, course_id, skill)

    def upsert_job_project(self, project_id: str, project_job: ProjectJob):
        return self._upsert_job_project(project_id, project_job)

    def create_job_project(self, project_job: ProjectJob):
        return self._create_job_project(project_job)

    def upsert_candidate_role_skills(self, payload: CandidateRoleSkills):
        return self._upsert_candidate_role_skills(payload)

    def upsert_job_grade(self, job_id: str, low_grade: str, high_grade: str):
        return self._upsert_job_grade(job_id, low_grade, high_grade)

    def upsert_job_subgrade(self, job_id: str, low_subgrade: str, high_subgrade: str):
        return self._upsert_job_subgrade(job_id, low_subgrade, high_subgrade)

    def upsert_job_function(self, job_id: str, function_id: str):
        return self._upsert_job_function(job_id, function_id)

    @abc.abstractmethod
    def _insert_candidate(self, pathfinder: PathfinderCandidate):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_candidate_by_id(self, candidate_id: str, pathfinder: PathfinderCandidate):
        raise NotImplementedError

    @abc.abstractmethod
    def _delete_candidate_by_id(self, candidate_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_job(self, pathfinder_job: PathfinderJob):
        raise NotImplementedError

    @abc.abstractmethod
    def _delete_job(self, job_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_skill(self, skill: Skill):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_skill(self, skill_id: str, skill: Skill):
        raise NotImplementedError

    @abc.abstractmethod
    def _delete_skill(self, skill_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_applications(self, applications: Applications):
        raise NotImplementedError

    @abc.abstractmethod
    def _add_applications(self, applications: Applications):
        raise NotImplementedError

    @abc.abstractmethod
    def _withdraw_applications(self, application: Applications):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_candidate_project(self, project_candidate: ProjectCandidate):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_candidate_project(self, project_id: str, project_candidate: ProjectCandidate):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_candidate_certificate(self, certificate: Certificate):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_candidate_certificate(self, certificate_id: str, certificate: Certificate):
        raise NotImplementedError

    @abc.abstractmethod
    def _delete_candidate_certificate(self, certificate_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_education(self, education: Education):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_education(self, education_id: str, education: Education):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_work_experience(self, work_experience: WorkExperience):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_work_experience(self, candidate_id, work_experience: WorkExperience):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_preferences(self, preferences: PathfinderCandidatePreferences):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_specialization(self, specialization: Specialization, specialization_skills: SpecializationSkills):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_specialization(self, specialization_id: str, specialization: Specialization,
                               specialization_skills: SpecializationSkills):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_visa_details(self, visa_details: VisaDetails):
        raise NotImplementedError

    def _delete_candidate_visa(self, delete_candidate_visa: DeleteCandidateVisa):
        raise NotImplementedError

    def _delete_candidate_cert(self, delete_candidate_visa: DeleteCandidateCert):
        raise NotImplementedError

    def _delete_candidate_education(self, delete_candidate_visa: DeleteCandidateEducation):
        raise NotImplementedError

    def _delete_candidate_project(self, delete_candidate_visa: DeleteCandidateProject):
        raise NotImplementedError

    def _delete_candidate_skill(self, delete_candidate_visa: DeleteCandidateSkill):
        raise NotImplementedError

    def _delete_candidate_work_exp(self, delete_candidate_visa: DeleteCandidateWorkExp):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_visa_details(self, candidate_id, visa_details: VisaDetails):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_bookmark(self, bookmark: Bookmark):
        raise NotImplementedError

    @abc.abstractmethod
    def _express_interest(self, interest: ExpressInterest):
        raise NotImplementedError

    @abc.abstractmethod
    def _add_job_feedback(self, job_feedback: JobFeedback):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_social_profiles(self, social_profiles: SocialProfiles):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_candidate_applicable_titles(self, applicable_titles: CandidateApplicableTitle):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_candidate_applicable_domains(self, applicable_domains: CandidateApplicableDomain):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_specialization_feedback(self, specialization_feedback: SpecializationFeedback):
        raise NotImplementedError

    @abc.abstractmethod
    def _revoke_specialization_interest(self, candidate_id: str, specialization_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _add_candidate_interested_skills(self, interested_skills: CandidateInterestedSkills):
        raise NotImplementedError

    @abc.abstractmethod
    def _add_skill_feedback(self, skill_feedback: SkillFeedback):
        raise NotImplementedError

    @abc.abstractmethod
    def _revoke_skill_interest(self, candidate_id: str, id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _express_interest_role(self, express_interest: ExpressInterestRole):
        raise NotImplementedError

    @abc.abstractmethod
    def _bookmark_careerpath(self, bookmark_careerpath: BookmarkCareerPath):
        raise NotImplementedError

    def _delete_bookmark_careerpath(self, career_path_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _delete_education(self, education_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _delete_work_experience(self, work_experience_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _delete_visa_details(self, visa_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _delete_bookmark(self, job_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _revoke_interest_in_career_path(self, candidate_id: str, role_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _add_interested_course(self, candidate_course: CandidateCourses):
        raise NotImplementedError

    @abc.abstractmethod
    def _mark_course_completed(self, candidate_id, course_id):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_job_project(self, project_id, project_job: ProjectJob):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_job_project(self, project_job: ProjectJob):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_candidate_onboarding_status(self, candidate_id: str, new_user: bool):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_profile_timestamp(self, candidate_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _add_course_skills(self, candidate_id: str, course_id: str, skill: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _delete_course_skills(self, candidate_id: str, course_id: str, skill: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_candidate_role_skills(self, payload: CandidateRoleSkills):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_job_grade(self, job_id: str, low_grade: str, high_grade: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_job_subgrade(self, job_id: str, low_subgrade: str, high_subgrade: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_job_function(self, job_id: str, function_id: str):
        raise NotImplementedError
