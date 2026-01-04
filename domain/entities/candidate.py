# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import Optional


class Candidate(object):

    def __init__(
            self,
            candidate_id: str,
            first_name: str,
            last_name: str,
            email: str,
            title: str,
            date_of_joining: str,
            subsidiary_id: Optional[str],
            role_id: str,
            location_id: str,
            function: Optional[str],
            line_manager_id: Optional[str],
            picture_url: Optional[str],
            resume_url: Optional[str],
            grade_id: str,
            sub_grade_id: Optional[str],
            linkedin: Optional[str],
            twitter: Optional[str],
            stackoverflow: Optional[str],
            github: Optional[str],
            new_user: bool,
            resume_ext: Optional[str],
            total_exp: Optional[int],
            applying_jobs: Optional[bool],
            employment_type: Optional[str],
            update_time: Optional[str],
            walkthrough_required: Optional[bool],
            resume_size=None,
            resume_uploaded_name=None,
            resume_uploaded_date=None
    ):
        self.candidate_id = candidate_id
        self.first_name = first_name
        self.last_name = last_name
        self.email = email
        self.title = title
        self.date_of_joining = date_of_joining
        self.subsidiary_id = subsidiary_id
        self.role_id = role_id
        self.location_id = location_id
        self.function = function
        self.line_manager_id = line_manager_id
        self.picture_url = picture_url
        self.resume_url = resume_url
        self.grade_id = grade_id
        self.sub_grade_id = sub_grade_id
        self.linkedin = linkedin
        self.twitter = twitter
        self.stackoverflow = stackoverflow
        self.github = github
        self.new_user = new_user
        self.resume_ext = resume_ext
        self.total_exp = total_exp
        self.applying_jobs = applying_jobs
        self.employment_type = employment_type
        self.update_time = update_time
        self.walkthrough_required = walkthrough_required
        self.resume_size = resume_size
        self.resume_uploaded_name = resume_uploaded_name
        self.resume_uploaded_date = resume_uploaded_date


