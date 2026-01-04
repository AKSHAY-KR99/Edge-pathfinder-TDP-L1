# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import pytz
import rollbar
from datetime import datetime
from sqlalchemy import and_, func
from domain.entities.job import Job
from domain.entities.user import User
from domain.entities.skill import Skill, DeleteCandidateSkill
from domain.entities.bookmark import Bookmark
from domain.entities.education import Education, DeleteCandidateEducation
from domain.models.pathfinder import PathfinderJob
from domain.entities.project_job import ProjectJob
from domain.entities.certificate import Certificate, DeleteCandidateCert
from domain.entities.visa_details import VisaDetails, DeleteCandidateVisa
from domain.entities.applications import Applications
from domain.entities.job_feedback import JobFeedback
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
from domain.abstract_repositories.pathfinder_repository import PathfinderRepository
from domain.entities.candidate_applicable_title import CandidateApplicableTitle
from domain.entities.candidate_applicable_domain import CandidateApplicableDomain
from domain.entities.candidate_interested_skills import CandidateInterestedSkills
from domain.entities.specialization_feedback import SpecializationFeedback


class PathfinderAdapter(PathfinderRepository):

    def __init__(self, session):
        super().__init__()
        self.session = session
        self.tz = pytz.timezone('Asia/Kolkata')

    def _insert_candidate(self, pathfinder: PathfinderCandidate):
        self.session.add(pathfinder)

    def _update_profile_timestamp(self, candidate_id: str):
        self.session.query(PathfinderCandidate).filter(
            PathfinderCandidate.candidate_id == candidate_id
        ).update(
            {
                PathfinderCandidate.update_time: datetime.now(self.tz).strftime('%Y-%m-%d %H:%M:%S')
            }
        )

    def _update_candidate_by_id(self, candidate_id, pathfinder: PathfinderCandidate):
        self.session.query(PathfinderCandidate).filter(PathfinderCandidate.candidate_id == candidate_id).update(
            {
                PathfinderCandidate.first_name: pathfinder.first_name,
                PathfinderCandidate.last_name: pathfinder.last_name,
                PathfinderCandidate.email: pathfinder.email,
                PathfinderCandidate.title: pathfinder.title,
                PathfinderCandidate.function: pathfinder.function,
                PathfinderCandidate.date_of_joining: pathfinder.date_of_joining,
                PathfinderCandidate.line_manager_id: pathfinder.line_manager_id,
                PathfinderCandidate.location_id: pathfinder.location_id,
                PathfinderCandidate.role_id: pathfinder.role_id,
                PathfinderCandidate.subsidiary_id: pathfinder.subsidiary_id,
                PathfinderCandidate.resume_url: pathfinder.resume_url,
                PathfinderCandidate.picture_url: pathfinder.picture_url,
                PathfinderCandidate.grade_id: pathfinder.grade_id,
                PathfinderCandidate.sub_grade_id: pathfinder.sub_grade_id,
                PathfinderCandidate.linkedin: pathfinder.linkedin,
                PathfinderCandidate.twitter: pathfinder.twitter,
                PathfinderCandidate.stackoverflow: pathfinder.stackoverflow,
                PathfinderCandidate.github: pathfinder.github,
                PathfinderCandidate.new_user: pathfinder.new_user,
                PathfinderCandidate.resume_ext: pathfinder.resume_ext,
                PathfinderCandidate.resume_size: pathfinder.resume_size,
                PathfinderCandidate.resume_uploaded_name: pathfinder.resume_uploaded_name,
                PathfinderCandidate.resume_uploaded_date: pathfinder.resume_uploaded_date,
                PathfinderCandidate.walkthrough_required: pathfinder.walkthrough_required,
                PathfinderCandidate.total_exp: pathfinder.total_exp
            }
        )

    def _delete_candidate_by_id(self, candidate_id: str):
        self.session.delete(candidate_id)

    def _upsert_job(self, pathfinder_job: PathfinderJob):
        job_exists = self.session.query(PathfinderJob).filter(PathfinderJob.job_id == pathfinder_job.job_id).first()
        if job_exists is None:
            self.session.add(pathfinder_job)
        else:
            pathfinder_job.id = str(job_exists.id)
            pathfinder_job.update_time = datetime.now(self.tz).strftime('%Y-%m-%d %H:%M:%S')
            self.session.merge(pathfinder_job)

    def _delete_job(self, job_id: str):
        self.session.query(Job).filter(Job.job_id == job_id).delete()

    def _upsert_skill(self, skill: Skill):
        skill_check = self.session.query(Skill).filter(and_(
            func.lower(Skill.name) == str(skill.name).lower(),
            Skill.candidate_id == skill.candidate_id
        )).first()
        if skill_check is None:
            self.session.add(skill)
        else:
            self.session.query(Skill).filter(Skill.id == skill_check.id).update(
                {
                    Skill.name: skill.name,
                    Skill.skill_type: skill.skill_type,
                    Skill.proficiency: skill.proficiency,
                    Skill.candidate_id: skill.candidate_id,
                    Skill.experience_in_years: skill.experience_in_years,
                    Skill.experience_in_months: skill.experience_in_months,
                    Skill.last_used_month: skill.last_used_month,
                    Skill.last_used_year: skill.last_used_year
                }
            )

    def _update_skill(self, skill_id: str, skill: Skill):
        self.session.query(Skill).filter(Skill.id == skill_id).update(
            {
                Skill.name: skill.name,
                Skill.skill_type: skill.skill_type,
                Skill.proficiency: skill.proficiency,
                Skill.candidate_id: skill.candidate_id,
                Skill.experience_in_years: skill.experience_in_years,
                Skill.experience_in_months: skill.experience_in_months,
                Skill.last_used_month: skill.last_used_month,
                Skill.last_used_year: skill.last_used_year
            }
        )

    def _delete_skill(self, skill_id: str):
        self.session.query(Skill).filter(Skill.id == skill_id).delete()

    def _upsert_applications(self, application: Applications):
        application_exists = self.session.query(Applications).filter(and_(
            Applications.candidate_id == application.candidate_id,
            Applications.job_id == application.job_id
        )).first()
        if application_exists is None:
            self.session.add(application)
        else:
            application.id = str(application_exists.id)
            self.session.merge(application)

    def _add_applications(self, application: Applications):
        application_exists = self.session.query(Applications).filter(and_(
            Applications.candidate_id == application.candidate_id,
            Applications.job_id == application.job_id
            )).first()
        if application_exists is None:
            self.session.add(application)
        else:
            application.id = str(application_exists.id)
            self.session.merge(application)

    def _withdraw_applications(self, application: Applications):
        fetch_application = self.session.query(Applications).filter(and_(
            Applications.candidate_id == application.candidate_id,
            Applications.job_id == application.job_id,
            Applications.application_status == 'applied'
        )).first()
        if fetch_application is not None:
            application.id = str(fetch_application.id)
            self.session.merge(application)

    def _upsert_candidate_project(self, project_candidate: ProjectCandidate):
        project_exists = self.session.query(ProjectCandidate).filter(and_(
            ProjectCandidate.candidate_id == project_candidate.candidate_id,
            ProjectCandidate.project_id == project_candidate.project_id,
            ProjectCandidate.assignment_start_date == project_candidate.assignment_start_date
        )).first()
        if project_exists is None:
            self.session.add(project_candidate)
        else:
            project_candidate.id = str(project_exists.id)
            self.session.merge(project_candidate)

    def _update_candidate_project(self, project_id: str, project_candidate: ProjectCandidate):
        project_candidate.id = project_id
        self.session.merge(project_candidate)

    def _upsert_candidate_certificate(self, certificate: Certificate):
        certificate_exists = self.session.query(Certificate).filter(and_(
            Certificate.candidate_id == certificate.candidate_id,
            Certificate.certificate_id == certificate.certificate_id,
            Certificate.title == certificate.title,
            Certificate.valid_from == certificate.valid_from,
            Certificate.valid_to == certificate.valid_to
        )).first()
        if certificate_exists is None:
            self.session.add(certificate)
        else:
            certificate.id = certificate_exists.id
            self.session.merge(certificate)

    def _update_candidate_certificate(self, certificate_id: str, certificate: Certificate):
        certificate.id = certificate_id
        self.session.merge(certificate)

    def _delete_candidate_certificate(self, certificate_id: str):
        self.session.query(Certificate).filter(Certificate.id == certificate_id).delete()

    def _upsert_education(self, education: Education):
        education_exists = self.session.query(Education).filter(and_(
            Education.candidate_id == education.candidate_id,
            Education.institute == education.institute,
            Education.course == education.course
        )).first()
        if education_exists is None:
            self.session.add(education)
        else:
            education.id = education_exists.id
            self.session.merge(education)

    def _update_education(self, education_id: str, education: Education):
        education.id = education_id
        self.session.merge(education)

    def _upsert_work_experience(self, work_experience: WorkExperience):
        work_exp_exists = self.session.query(WorkExperience).filter(and_(
            WorkExperience.candidate_id == work_experience.candidate_id,
            WorkExperience.title == work_experience.title,
            WorkExperience.company == work_experience.company
        )).first()
        if work_exp_exists is None:
            self.session.add(work_experience)
        else:
            work_experience.id = work_exp_exists.id
            self.session.merge(work_experience)

    def _update_work_experience(self, work_experience_id: str, work_experience: WorkExperience):
        work_experience.id = work_experience_id
        self.session.merge(work_experience)

    def _upsert_preferences(self, preferences: PathfinderCandidatePreferences):
        preference_exists = self.session.query(PathfinderCandidatePreferences).\
            filter(PathfinderCandidatePreferences.candidate_id == preferences.candidate_id).first()
        if preference_exists is None:
            self.session.add(preferences)
        else:
            preferences.id = str(preference_exists.id)
            self.session.merge(preferences)

    def _create_specialization(self, specialization: Specialization, specialization_skills: SpecializationSkills):
        if specialization_skills is not None:
            specialization.skills = specialization_skills
        self.session.add(specialization)

    def _update_specialization(self, specialization_id: str, specialization: Specialization,
                               specialization_skills: SpecializationSkills):
        if specialization_skills is not None:
            specialization.skills = specialization_skills
        specialization.id = specialization_id
        self.session.merge(specialization)

    def _upsert_visa_details(self, visa_details: VisaDetails):
        visa_exists = self.session.query(VisaDetails).filter(and_(
            VisaDetails.candidate_id == visa_details.candidate_id,
            VisaDetails.visa_type == visa_details.visa_type,
            VisaDetails.country == visa_details.country
        )).first()
        if visa_exists is None:
            self.session.add(visa_details)
        else:
            visa_details.id = visa_exists.id
            self.session.merge(visa_details)

    def _delete_candidate_visa(self, delete_candidate_visa: DeleteCandidateVisa):
        self.session.query(VisaDetails).filter(
            VisaDetails.cand_visa_id == delete_candidate_visa.cand_visa_id).delete()

    def _delete_candidate_cert(self, delete_candidate_cert: DeleteCandidateCert):
        self.session.query(Certificate).filter(
            Certificate.cand_cert_id == delete_candidate_cert.cand_cert_id).delete()

    def _delete_candidate_education(self, delete_candidate_education: DeleteCandidateEducation):
        self.session.query(Education).filter(
            Education.cand_education_id == delete_candidate_education.cand_education_id).delete()

    def _delete_candidate_project(self, delete_candidate_project: DeleteCandidateProject):
        self.session.query(ProjectCandidate).filter(
            ProjectCandidate.cand_proj_id == delete_candidate_project.cand_proj_id).delete()

    def _delete_candidate_skill(self, delete_candidate_skill: DeleteCandidateSkill):
        self.session.query(Skill).filter(
            Skill.cand_skill_id == delete_candidate_skill.cand_skill_id).delete()

    def _delete_candidate_work_exp(self, delete_candidate_work_exp: DeleteCandidateWorkExp):
        self.session.query(WorkExperience).filter(
            WorkExperience.cand_work_exp_id == delete_candidate_work_exp.cand_work_exp_id).delete()

    def _update_visa_details(self, visa_details_id: str, visa_details: VisaDetails):
        self.session.query(VisaDetails).filter(VisaDetails.id == visa_details_id).update(
            {
                VisaDetails.candidate_id: visa_details.candidate_id,
                VisaDetails.visa_type: visa_details.visa_type,
                VisaDetails.country: visa_details.country,
                VisaDetails.valid_from: visa_details.valid_from,
                VisaDetails.valid_till: visa_details.valid_till
            }
        )

    def _create_bookmark(self, bookmark: Bookmark):
        bookmark_exists = self.session.query(Bookmark).filter(and_(
            Bookmark.candidate_id == bookmark.candidate_id,
            Bookmark.job_id == bookmark.job_id
        )).first()
        if bookmark_exists is None:
            self.session.add(bookmark)

    def _express_interest(self, interest: ExpressInterest):
        self.session.add(interest)

    def _add_job_feedback(self, job_feedback: JobFeedback):
        self.session.add(job_feedback)

    def _update_candidate_onboarding_status(self, candidate_id: str, new_user: bool):
        self.session.query(PathfinderCandidate).filter(
            PathfinderCandidate.candidate_id == candidate_id
        ).update(
            {
                PathfinderCandidate.new_user: new_user
            }
        )

    def _update_social_profiles(self, social_profiles: SocialProfiles):
        self.session.query(PathfinderCandidate).\
            filter(PathfinderCandidate.candidate_id == social_profiles.candidate_id).update(
            {
                PathfinderCandidate.linkedin: social_profiles.linkedin,
                PathfinderCandidate.twitter: social_profiles.twitter,
                PathfinderCandidate.stackoverflow: social_profiles.stackoverflow,
                PathfinderCandidate.github: social_profiles.github
            }
        )

    def _upsert_candidate_applicable_titles(self, applicable_titles: CandidateApplicableTitle):
        applicable_titles_exists = self.session.query(CandidateApplicableTitle).\
            filter(CandidateApplicableTitle.candidate_id == applicable_titles.candidate_id).first()
        if applicable_titles_exists is None:
            self.session.add(applicable_titles)
        else:
            applicable_titles.id = str(applicable_titles_exists.id)
            self.session.merge(applicable_titles)

    def _upsert_candidate_applicable_domains(self, applicable_domains: CandidateApplicableDomain):
        applicable_domains_exists = self.session.query(CandidateApplicableDomain). \
            filter(CandidateApplicableDomain.candidate_id == applicable_domains.candidate_id).first()
        if applicable_domains_exists is None:
            self.session.add(applicable_domains)
        else:
            applicable_domains.id = str(applicable_domains_exists.id)
            self.session.merge(applicable_domains)

    def _create_specialization_feedback(self, specialization_feedback: SpecializationFeedback):
        self.session.add(specialization_feedback)

    def _add_candidate_interested_skills(self, interested_skills: CandidateInterestedSkills):
        check_skills_exists = self.session.query(CandidateInterestedSkills).\
            filter(CandidateInterestedSkills.skill_name == interested_skills.skill_name,
                   CandidateInterestedSkills.candidate_id == interested_skills.candidate_id).first()
        if check_skills_exists is None:
            self.session.add(interested_skills)
        else:
            interested_skills.id = str(check_skills_exists.id)
            self.session.merge(interested_skills)

    def _add_skill_feedback(self, skill_feedback: SkillFeedback):
        self.session.add(skill_feedback)

    def _revoke_specialization_interest(self, candidate_id: str, specialization_id: str):
        self.session.query(Specialization).filter(
            Specialization.candidate_id == candidate_id, Specialization.id == specialization_id
        ).update(
            {
                Specialization.active: False
            }
        )

    def _revoke_skill_interest(self, candidate_id: str, id: str):
        self.session.query(CandidateInterestedSkills).filter(
            CandidateInterestedSkills.candidate_id == candidate_id, CandidateInterestedSkills.id == id
        ).update(
            {
                CandidateInterestedSkills.active: False
            }
        )

    def _express_interest_role(self, express_interest: ExpressInterestRole):
        self.session.add(express_interest)

    def _bookmark_careerpath(self, bookmark_careerpath: BookmarkCareerPath):
        self.session.add(bookmark_careerpath)

    def _delete_bookmark_careerpath(self, career_path_id: str):
        self.session.query(BookmarkCareerPath).filter(BookmarkCareerPath.id == career_path_id).delete()

    def _delete_education(self, education_id: str):
        self.session.query(Education).filter(Education.id == education_id).delete()

    def _delete_work_experience(self, work_experience_id: str):
        self.session.query(WorkExperience).filter(WorkExperience.id == work_experience_id).delete()

    def _delete_visa_details(self, visa_id: str):
        self.session.query(VisaDetails).filter(VisaDetails.id == visa_id).delete()

    def _delete_bookmark(self, job_id: str):
        self.session.query(Bookmark).filter(Bookmark.id == job_id).delete()

    def _revoke_interest_in_career_path(self, candidate_id: str, role_id: str):
        self.session.query(ExpressInterestRole).filter(
            ExpressInterestRole.candidate_id == candidate_id, ExpressInterestRole.role_id == role_id
        ).update(
            {
                ExpressInterestRole.active: False
            }
        )

    def _add_interested_course(self, candidate_course: CandidateCourses):
        self.session.add(candidate_course)

    def _mark_course_completed(self, candidate_id: str, course_id: str):
        self.session.query(CandidateCourses).filter(
            CandidateCourses.candidate_id == candidate_id, CandidateCourses.course_id == course_id
        ).update(
            {
                CandidateCourses.completed: True
            }
        )

    def _upsert_job_project(self, project_id: str, project_job: ProjectJob):
        project_exists = self.session.query(ProjectJob).filter(ProjectJob.project_id == project_id).first()
        if project_exists is None:
            self.session.add(project_job)
        else:
            project_job.id = project_exists.id
            self.session.merge(project_job)

    def _create_job_project(self, project_job: ProjectJob):
        self.session.add(project_job)

    def _add_course_skills(self, candidate_id: str, course_id: str, skill: str):
        course = self.session.query(CandidateCourses).filter(
            and_(
                CandidateCourses.candidate_id == candidate_id,
                CandidateCourses.course_id == course_id
            )
        ).first()
        if course is not None:
            if course.skills is not None:
                skills = list(course.skills)
                skills.append(skill)
                course.skills = skills
            else:
                course.skills = [skill]
            self.session.merge(course)

    def _delete_course_skills(self, candidate_id: str, course_id: str, skill: str):
        course = self.session.query(CandidateCourses).filter(
            and_(
                CandidateCourses.candidate_id == candidate_id,
                CandidateCourses.course_id == course_id
            )
        ).first()
        if course is not None:
            if course.skills is not None:
                skills = list(course.skills)
                if skill in skills:
                    skills.remove(skill)
                    course.skills = skills
                    self.session.merge(course)

    def _upsert_candidate_role_skills(self, payload: CandidateRoleSkills):
        check_entry = self.session.query(CandidateRoleSkills).filter(
            and_(
                CandidateRoleSkills.candidate_id == payload.candidate_id,
                CandidateRoleSkills.role_id == payload.role_id
            )
        ).first()
        if check_entry is not None:
            payload.id = str(check_entry.id)
            self.session.merge(payload)
        else:
            self.session.add(payload)

    def _upsert_job_grade(self, job_id: str, low_grade: str, high_grade: str):
        job_exists = self.session.query(PathfinderJob).filter(PathfinderJob.job_id == job_id).first()
        if job_exists:
            job_exists.grade_id = high_grade
            self.session.merge(job_exists)

    def _upsert_job_subgrade(self, job_id: str, low_subgrade: str, high_subgrade: str):
        job_exists = self.session.query(PathfinderJob).filter(PathfinderJob.job_id == job_id).first()
        if job_exists:
            job_exists.sub_grade_id = high_subgrade
            self.session.merge(job_exists)

    def _upsert_job_function(self, job_id: str, function_id: str):
        job_exists = self.session.query(PathfinderJob).filter(PathfinderJob.job_id == job_id).first()
        if job_exists:
            job_exists.function_id = function_id
            self.session.merge(job_exists)
