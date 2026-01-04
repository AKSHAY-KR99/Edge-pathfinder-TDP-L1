from datetime import datetime

from marshmallow import Schema, fields, validate, validates_schema, ValidationError


def strip_date(data: dict, key: str, fmt="%Y-%m-%d") -> datetime:
    try:
        if data[key] is None:
            return None
        return datetime.strptime(data[key], fmt)
    except ValueError as err:
        raise ValidationError({key: str(err)})


class SkillWriteSchema(Schema):
    id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    name = fields.String(required=True, allow_none=False, validate=validate.Length(min=1))
    skill_type = fields.String(required=True, allow_none=False,
                               validate=[validate.OneOf(['primary', 'secondary'])])
    proficiency = fields.String(required=True, allow_none=True)
    experience_in_years = fields.Integer(required=True, allow_none=True)
    experience_in_months = fields.Integer(required=True, allow_none=True)
    last_used_month = fields.Integer(required=True, allow_none=True)
    last_used_year = fields.Integer(required=True, allow_none=True)


class ApplicationsWriteSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    job_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class ApplicationsIngestionSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    job_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    application_status = fields.String(required=True, allow_none=True)
    rejection_reason = fields.String(required=True, allow_none=True)
    applied_on = fields.String(required=True, allow_none=True)

    @validates_schema
    def validate_dates(self, data, **kwargs):
        min_date = strip_date(data, 'applied_on')


class ProjectCandidateWriteSchema(Schema):
    id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    project_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    project_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    allocation_percentage = fields.Integer(required=True, allow_none=True)
    skills = fields.List(fields.String(), required=True, allow_none=True)
    responsibilities = fields.String(required=True, allow_none=True)
    is_current_employee = fields.Boolean(required=True, allow_none=True)
    members = fields.List(fields.String(allow_none=True), required=True, allow_none=True)
    assignment_start_date = fields.String(required=True, allow_none=False, validate=validate.Length(min=1))
    assignment_end_date = fields.String(required=True, allow_none=False, validate=validate.Length(min=1))
    role_id = fields.String(required=True, allow_none=True)
    account_id = fields.String(required=True, allow_none=True)
    parsed_role_name = fields.String(required=False, allow_none=True)
    cand_proj_id = fields.String(required=False, allow_none=True)
    #Flag to check either it is company project or parsed resume project. Flag
    #will be True if it is company project(candidate who works in the same company)
    is_company_project = fields.Boolean(required=False, allow_none=True)


    @validates_schema
    def validate_dates(self, data, **kwargs):
        min_date = strip_date(data, 'assignment_start_date')
        max_date = strip_date(data, 'assignment_end_date')
        if min_date is not None and max_date is not None:
            if min_date > max_date:
                raise ValidationError("start_date should be lesser than end_date")


class ProjectJobWriteSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    project_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    status = fields.String(required=True, allow_none=True)
    start_date = fields.String(required=True, allow_none=True)
    end_date = fields.String(required=True, allow_none=False)
    account_id = fields.String(required=True, allow_none=True)
    account_name = fields.String(required=False, allow_none=True)
    short_name = fields.String(required=False, allow_none=True)
    cost_center = fields.String(required=False, allow_none=True)
    effective_date = fields.String(required=False, allow_none=True)
    description = fields.String(required=False, allow_none=True)
    subsidiary_id = fields.String(required=False, allow_none=True)
    skills = fields.List(fields.String(validate=validate.Length(min=1)), required=False, allow_none=True)

    @validates_schema
    def validate_dates(self, data, **kwargs):
        min_date = strip_date(data, 'start_date')
        max_date = strip_date(data, 'end_date')
        if min_date is not None and max_date is not None:
            if min_date > max_date:
                raise ValidationError("start_date should be lesser than end_date")


class CertificationWriteSchema(Schema):
    id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    certificate_id = fields.String(required=True, allow_none=True)
    certificate_url = fields.String(required=True, allow_none=True)
    title = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    issued_by = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    valid_from = fields.String(required=True, allow_none=True)
    valid_to = fields.String(required=True, allow_none=True)
    skills = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    image_url = fields.String(required=False, allow_none=True)
    expires = fields.Boolean(required=False, allow_none=True)
    extension_type = fields.String(required=False, allow_none=True)
    file_name = fields.String(required=False, allow_none=True)
    certificate_name = fields.String(required=False, allow_none=True)
    valid_till = fields.String(required=False, allow_none=True)
    cand_cert_id = fields.String(required=False, allow_none=True)

    @validates_schema
    def validate_dates(self, data, **kwargs):
        min_date = strip_date(data, 'valid_from')
        max_date = strip_date(data, 'valid_to')
        if min_date is not None and max_date is not None:
            if min_date > max_date:
                raise ValidationError("Valid from date should be lesser than Valid to date")


class SkillWriteSchema(Schema):
    id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    name = fields.String(required=True, allow_none=False, validate=validate.Length(min=1))
    skill_type = fields.String(required=True, allow_none=False,
                               validate=[validate.OneOf(['primary', 'secondary'])])
    proficiency = fields.String(required=True)
    experience_in_years = fields.Integer(required=True, allow_none=True)
    experience_in_months = fields.Integer(required=True, allow_none=True)
    last_used_month = fields.Integer(required=True, allow_none=True)
    last_used_year = fields.Integer(required=True, allow_none=True)
    skill_proficiency = fields.String(required=False, allow_none=True)
    last_used = fields.String(required=False, allow_none=True)
    experience_in_skill = fields.String(required=False, allow_none=True)
    cand_skill_id = fields.String(required=False, allow_none=True)


class EducationWriteSchema(Schema):
    id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    institute = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    course = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    start_date = fields.String(required=True, allow_none=True)
    end_date = fields.String(required=True, allow_none=True)
    score = fields.String(required=True, allow_none=True)
    studying = fields.Boolean(required=True, allow_none=True)
    location_id = fields.String(required=False, allow_none=True)
    location = fields.String(required=False, allow_none=True)
    cand_education_id = fields.String(required=False, allow_none=True)

    @validates_schema
    def validate_dates(self, data, **kwargs):
        min_date = strip_date(data, 'start_date')
        max_date = strip_date(data, 'end_date')
        if min_date is not None and max_date is not None:
            if min_date > max_date:
                raise ValidationError("start_date should be lesser than end_date")


class WorkExperienceWriteSchema(Schema):
    id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    title = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    employment_type = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    company = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    start_date = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    end_date = fields.String(required=True, allow_none=True)
    responsibilities = fields.String(required=True, allow_none=True)
    organisation = fields.String(required=False, allow_none=True)
    current_working_status = fields.Boolean(required=True, allow_none=False)
    location_id = fields.String(required=False, allow_none=True)
    location = fields.String(required=False, allow_none=True)
    cand_work_exp_id = fields.String(required=False, allow_none=True)

    @validates_schema
    def validate_dates(self, data, **kwargs):
        min_date = strip_date(data, 'start_date')
        max_date = strip_date(data, 'end_date')
        if min_date is not None and max_date is not None:
            if min_date > max_date:
                raise ValidationError("start_date should be lesser than end_date")


class PreferencesIngestionSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    role_preferences = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    title_preferences = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    skill_preferences = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    function_preferences = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    grade_preferences = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    location_preferences = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    manager_preferences = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    account_preferences = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    event_payload = fields.Dict(required=False, allow_none=True)

class PreferencesWriteSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    accounts = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    functions = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    grades = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    locations = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    managers = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    skills = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    roles = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    titles = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    event_payload = fields.Dict(required=False, allow_none=True)

class SpecializationWriteSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    id = fields.String(required=True, allow_none=True)
    specialization_name = fields.String(required=True, allow_none=True)
    specialization_reason = fields.String(required=True, allow_none=True)
    specialization_interest = fields.Boolean(required=True, allow_none=True)
    active = fields.Boolean(required=True, allow_none=True)
    specialization_skills = fields.List(fields.Dict(), required=True, allow_none=False)


class VisaDetailsWriteSchema(Schema):
    id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    visa_type = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    country = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    valid_from = fields.String(required=True, allow_none=True)
    valid_till = fields.String(required=True, allow_none=True)
    cand_visa_id = fields.String(required=False, allow_none=True)

    @validates_schema
    def validate_dates(self, data, **kwargs):
        min_date = strip_date(data, 'valid_from')
        max_date = strip_date(data, 'valid_till')
        if min_date is not None and max_date is not None:
            if min_date > max_date:
                raise ValidationError("Valid from date should be lesser than Valid to date")


class JobSearchSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    query = fields.String(required=True, allow_none=True)
    location = fields.String(required=True, allow_none=True)

class JobSearchApplyFilter(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    query = fields.String(required=True, allow_none=True)
    location = fields.String(required=True, allow_none=True)
    pg_no = fields.Integer(required=True, strict=True, allow_none=False)
    smart_job_filters = fields.List(
        fields.Dict(keys=fields.String(validate=[validate.OneOf(["filter_id", "value"])], required=True),
                    values=fields.String(required=True)), required=True, allow_none=True)
    standard_filters = fields.List(
        fields.Dict(keys=fields.String(validate=[validate.OneOf(["filter_id", "value"])], required=True),
                    values=fields.String(required=True)), required=True, allow_none=True)
    smart_job_sorting = fields.String(required=True, allow_none=True)
    show_jobs = fields.List(fields.String(validate=validate.Length(min=1)),required=True, allow_none=True)


class BookmarksWriteSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    job_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class ExpressInterestSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    job_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class JobFeedbackWriteSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    job_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    reason = fields.String(required=True, allow_none=True)
    rating = fields.Integer(required=True, strict=True, allow_none=False)
    relevant = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)
    preferred = fields.Boolean(required=True, allow_none=True)


class ApplyFiltersSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    pg_no = fields.Integer(required=True, strict=True, allow_none=False)
    smart_job_filters = fields.List(
        fields.Dict(keys=fields.String(validate=[validate.OneOf(["filter_id", "value"])], required=True),
                    values=fields.String(required=True)), required=True, allow_none=True)
    standard_filters = fields.List(
        fields.Dict(keys=fields.String(validate=[validate.OneOf(["filter_id", "value"])], required=True),
                    values=fields.String(required=True)), required=True, allow_none=True)
    smart_job_sorting = fields.String(required=True, allow_none=True)


class SocialProfileUpdateSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    linkedin = fields.String(required=True, allow_none=True)
    twitter = fields.String(required=True, allow_none=True)
    stackoverflow = fields.String(required=True, allow_none=True)
    github = fields.String(required=True, allow_none=True)


class ApplicableDomainsWriteSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    domains = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)


class ApplicableTitlesWriteSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    titles = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)


class SpecializationFeedbackSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    specialization_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    liked = fields.Boolean(required=True, allow_none=True)
    rank = fields.Integer(required=True, strict=True, allow_none=True)
    feedback = fields.String(required=True, allow_none=True)
    skills = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=True)


class CandidateInterestedSkillsSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    skill_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class ExpressInterestRoleSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    role_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class SkillFeedbackSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    skill_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    liked = fields.Boolean(required=True, allow_none=True)
    rank = fields.Integer(required=True, strict=True, allow_none=True)
    feedback = fields.String(required=True, allow_none=True)


class RevokeSpecializationInterestSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    specialization_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class RevokeInterestInSkillSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class BookmarkCareerPathSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    role_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    role_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class RevokeInterestCareerPathSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    role_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    active = fields.Boolean(required=True, allow_none=True)


class CourseSkillsSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    course_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    skill = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class CandidateRoleSkillsSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    role_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    title = fields.String(required=True, validate=validate.Length(min=1), allow_none=True)
    skills = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=False)


class AddInterestedCoursesSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    course_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class MarkCourseCompletedSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    course_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class CandidateResumeSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    extension_type = fields.String(required=False, allow_none=True)
    file_name = fields.String(required=True, allow_none=False)
    resume_text = fields.String(required=True, allow_none=False)


class CertificatePictureSchema(Schema):
    certificate = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    extension_type = fields.String(required=True, allow_none=True)
    file_name = fields.String(required=True, allow_none=True)
    id = fields.String(required=True, allow_none=True)


class CandidateIngestionSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    first_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    last_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    role_id = fields.String(required=True, allow_none=False)
    city = fields.String(required=True, allow_none=False)
    country = fields.String(required=True, allow_none=False)
    email = fields.String(required=True, allow_none=False)
    title = fields.String(required=True, allow_none=False)
    date_of_joining = fields.String(required=True, allow_none=False)
    employment_type = fields.String(required=True, allow_none=True)
    total_exp = fields.Integer(required=True, allow_none=True)
    grade_id = fields.String(required=True, allow_none=False)
    sub_grade = fields.String(required=True, allow_none=True)
    line_manager_id = fields.String(required=True, allow_none=True)
    function = fields.String(required=False, allow_none=True)
    applying_jobs = fields.Boolean(required=False, allow_none=True)
    ##location_id = fields.String(required=False, allow_none=True)
    # account_id and name: these attributes are coming from data pipeline.
    #account_id = fields.String(required=False, allow_none=True)
    #name = fields.String(required=False, allow_none=True)
    client_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    tenant_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class CandidateWritePostSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    first_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    last_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    email = fields.Email(required=True, allow_none=False)
    title = fields.String(required=True, allow_none=False)
    date_of_joining = fields.String(required=True, allow_none=False)
    employment_type = fields.String(required=True, allow_none=True)
    applying_jobs = fields.Boolean(required=False, allow_none=True)
    total_exp = fields.Integer(required=True, allow_none=True)
    city = fields.String(required=True, allow_none=False)
    country = fields.String(required=True, allow_none=False)
    grade_id = fields.String(required=True, allow_none=False)
    sub_grade = fields.String(required=True, allow_none=True)
    role_id = fields.String(required=True, allow_none=False)
    function = fields.String(required=False, allow_none=True)
    subsidiary_id = fields.String(required=False, allow_none=True)
    line_manager_id = fields.String(required=True, allow_none=True)
    #new_user = fields.Boolean(required=False, allow_none=False)
    #walkthrough_required = fields.Boolean(required=False, allow_none=True)
    # account_id and name: these attributes are coming from data pipeline.
    #account_id = fields.String(required=False, allow_none=True)
    #name = fields.String(required=False, allow_none=True)
    # resume_url = fields.String(required=False, allow_none=True)
    # picture_url = fields.String(required=False, allow_none=True)
    # linkedin = fields.String(required=False, allow_none=True)
    # twitter = fields.String(required=False, allow_none=True)
    # stackoverflow = fields.String(required=False, allow_none=True)
    # github = fields.String(required=False, allow_none=True)
    #resume_ext = fields.String(required=False, allow_none=True)
    client_id = fields.String(required=True, allow_none=False)
    tenant_id = fields.String(required=True, allow_none=False)

    @validates_schema
    def validate_dates(self, data, **kwargs):
        if data['date_of_joining'] != '':
            date_of_joining = strip_date(data, 'date_of_joining')


class CandidateWritePutSchema(Schema):
    candidate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    first_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=True)
    last_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=True)
    email = fields.Email(required=True, allow_none=False)
    title = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    date_of_joining = fields.String(required=True, allow_none=True, validate=validate.Length(min=1))
    function = fields.String(required=True, allow_none=True, validate=validate.Length(min=1))
    subsidiary_id = fields.String(required=True, allow_none=True)
    role_id = fields.String(required=True, allow_none=True)
    location_id = fields.String(required=False, allow_none=True)
    line_manager_id = fields.String(required=True, allow_none=True)
    resume_url = fields.String(required=True, allow_none=True)
    picture_url = fields.String(required=True, allow_none=True)
    grade_id = fields.String(required=True, allow_none=True)
    sub_grade_id = fields.String(required=True, allow_none=True)
    linkedin = fields.String(required=True, allow_none=True)
    twitter = fields.String(required=True, allow_none=True)
    stackoverflow = fields.String(required=True, allow_none=True)
    github = fields.String(required=True, allow_none=True)
    new_user = fields.Boolean(required=False, allow_none=True)
    resume_ext = fields.String(required=False, allow_none=True)
    resume_size = fields.String(required=False, allow_none=True)
    resume_uploaded_name = fields.String(required=False, allow_none=True)
    resume_uploaded_date = fields.String(required=False, allow_none=True)
    total_exp = fields.Integer(required=True, allow_none=True)
    applying_jobs = fields.Boolean(required=False, allow_none=True)
    employment_type = fields.String(required=True, allow_none=True)
    walkthrough_required = fields.Boolean(required=False, allow_none=True)


class JobWriteSchema(Schema):
    job_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    title = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    open_positions = fields.Integer(required=True, allow_none=False)
    hot_job = fields.String(required=True, allow_none=True)
    education_qualification = fields.String(required=True, allow_none=True)
    external_job_code = fields.String(required=True, allow_none=True)
    experience_upper = fields.Integer(required=True, allow_none=True)
    experience_lower = fields.Integer(required=True, allow_none=True)
    position_start_date = fields.String(required=True, allow_none=True)
    posted_date = fields.String(required=True, allow_none=False)
    apply_by = fields.String(required=True, allow_none=True)
    job_description = fields.String(required=True, allow_none=False)
    start_date = fields.String(required=True, allow_none=True)
    end_date = fields.String(required=True, allow_none=True)
    demand_status = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    resource_manager_id = fields.String(required=True, allow_none=True)
    hiring_manager_id = fields.String(required=True, allow_none=True)
    primary_skills = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=False)
    secondary_skills = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=False)
    additional_skills = fields.List(fields.String(allow_none=True), required=True, allow_none=True)
    shift = fields.String(required=True, allow_none=True)
    city = fields.String(required=True, allow_none=True)
    state = fields.String(required=False, allow_none=True)
    country = fields.String(required=True, allow_none=True)
    grade_id = fields.String(required=True, allow_none=False)
    sub_grade = fields.String(required=True, allow_none=True)
    role_id = fields.String(required=True, allow_none=True)
    account_id = fields.String(required=True, allow_none=True)
    project_id = fields.String(required=True, allow_none=False, validate=validate.Length(min=1))
    function_id = fields.String(required=True, allow_none=True)
    domain_id = fields.String(required=False, allow_none=True)
    practice_id = fields.String(required=False, allow_none=True)
    bu_id = fields.String(required=False, allow_none=True)
    department_id = fields.String(required=False, allow_none=True)
    tenant_id = fields.String(required=False, allow_none=True)
    client_id = fields.String(required=False, allow_none=True)

    @validates_schema
    def validate_dates(self, data, **kwargs):
        min_date = strip_date(data, 'start_date')
        max_date = strip_date(data, 'end_date')
        if min_date is not None and max_date is not None:
            if min_date > max_date:
                raise ValidationError("start_date should be lesser than end_date")


class LineManagerApprovalApplication(Schema):
    candidate_id = fields.String(required=True)
    job_id = fields.String(required=True)
    release_date = fields.String(required=False, allow_none=True)
    rejected_date = fields.String(required=False, allow_none=True)
    application_status = fields.String(required=False, allow_none=True)
    rejected = fields.Boolean(required=False, allow_none=True)
    rejection_reason = fields.String(required=True, allow_none=True)
    additional_comment = fields.String(required=True, allow_none=True)
    lm_check = fields.Boolean(required=True, allow_none=False)
    rm_check = fields.Boolean(required=False, allow_none=True)
    proj_manager_count = fields.String(required=False, allow_none=True)

class CustomGradeIngestionSchema(Schema):
    entity = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    job_id = fields.String(required=True, allow_none=True)
    job_name = fields.String(required=True, allow_none=True)
    low_band = fields.String(required=True, allow_none=True)
    high_band = fields.String(required=True, allow_none=True)


class CustomSubGradeIngestionSchema(Schema):
    entity = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    job_id = fields.String(required=True, allow_none=True)
    job_name = fields.String(required=True, allow_none=True)
    low_subband = fields.String(required=True, allow_none=True)
    high_subband = fields.String(required=True, allow_none=True)


class CustomJobHandlerIngestionSchema(Schema):
    handler = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    data = fields.Dict(required=True, validate=validate.Length(min=1))


class CustomJobIngestionSchema(Schema):
    entity = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    update_items = fields.List(fields.Nested(CustomJobHandlerIngestionSchema), required=True, validate=validate.Length(min=1))

