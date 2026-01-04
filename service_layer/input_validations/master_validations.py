from datetime import datetime

from marshmallow import Schema, fields, validate, validates_schema, ValidationError


def strip_date(data: dict, key: str, fmt="%Y-%m-%d") -> datetime:
    try:
        if data[key] is None:
            return None
        return datetime.strptime(data[key], fmt)
    except ValueError as err:
        raise ValidationError({key: str(err)})


class RoleWriteSchema(Schema):
    role_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    role_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    role_description = fields.String(required=True, allow_none=True)
    grade_id = fields.String(required=True, allow_none=True)
    job_family_id = fields.String(required=True, allow_none=True)
    career_stream_id = fields.String(required=True, allow_none=True)
    sub_job_family_id = fields.String(required=True, allow_none=True)
    sub_grade_id = fields.String(required=True, allow_none=True)
    job_titles = fields.List(fields.String(required=True, allow_none=False), required=True, allow_none=True)
    role_type = fields.String(required=False, allow_none=True)
    is_active = fields.Boolean(required=False, allow_none=True)

class RoleUpdateSchema(Schema):
    role_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class CertificateMasterWriteSchema(Schema):
    certificate_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    certificate_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    issued_by = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    certification_url = fields.String(required=True, allow_none=True)
    effective_date = fields.String(required=False, allow_none=True)
    validity = fields.String(required=False, allow_none=True)
    activate = fields.Boolean(required=False, allow_none=True)
    skills = fields.List(fields.String(validate=validate.Length(min=1)), required=True, allow_none=False)

    @validates_schema
    def validate_dates(self, data, **kwargs):
        effective_date = validity = None
        if data.get('effective_date', False):
            effective_date = strip_date(data, 'effective_date')
        if data.get('validity', False):
            validity = strip_date(data, 'validity')
        if effective_date is not None and validity is not None:
            if effective_date > validity:
                raise ValidationError("Validity should be greater than Effective Date")


class LocationWriteSchema(Schema):
    id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    city = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    country = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    state = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    post_code = fields.String(required=True, allow_none=True)
    time_zone = fields.String(required=True, allow_none=True)
    is_active = fields.Boolean(required=False, allow_none=True)


class GradeWriteSchema(Schema):
    id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    grade_code = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    grade_description = fields.String(required=True, allow_none=True)
    grade_level = fields.Integer(required=True, allow_none=False, strict=True)
    exp_min = fields.Integer(required=True, allow_none=True)
    exp_max = fields.Integer(required=True, allow_none=True)
    #sub_grades = fields.List(fields.Dict(), required=False, allow_none=True)


class SubGradeWriteSchema(Schema):
    id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    grade_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    sub_grade_code = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    sub_grade_description = fields.String(required=True, validate=validate.Length(min=1), allow_none=True)
    sub_grade_level = fields.Integer(required=True, allow_none=False, strict=True)


class AccountWriteSchema(Schema):
    account_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    account_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class PracticeWriteSchema(Schema):
    practice_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    practice_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class CareerStreamWriteSchema(Schema):
    career_stream_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    career_stream_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class JobFamilyWriteSchema(Schema):
    job_family_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    job_family_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class FunctionWriteSchema(Schema):
    function_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    short_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    description = fields.String(required=False, allow_none=True)
    function_status = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    primary_parent = fields.String(required=False, allow_none=True)
    secondary_parents = fields.List(fields.String(), required=False, allow_none=True)
    primary_location = fields.String(required=False, allow_none=True)
    other_locations = fields.List(fields.String(), required=False, allow_none=True)
    cost_center = fields.String(required=False, allow_none=True)


class OrganisationWriteSchema(Schema):
    org_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    org_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=True)
    short_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=True)
    org_status = fields.String(required=True, validate=validate.Length(min=1), allow_none=True)
    effective_date = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    cost_center = fields.String(required=True, validate=validate.Length(min=1), allow_none=True)


class SubsidiaryWriteSchema(Schema):
    subsidiary_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    description = fields.String(required=True, validate=validate.Length(min=1), allow_none=True)
    status = fields.String(required=True, validate=validate.Length(min=1), allow_none=True)
    short_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    primary_industry = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    effective_date = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    organisation_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    cost_center = fields.String(required=True, validate=validate.Length(min=1), allow_none=True)


class SkillMasterWriteSchema(Schema):
    skill_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    skill_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class TitleWriteSchema(Schema):
    title_id = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    title_name = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)


class VisaMasterWriteSchema(Schema):
    visa_country = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    visa_type = fields.String(required=True, validate=validate.Length(min=1), allow_none=False)
    category = fields.String(required=True, allow_none=True)
    description = fields.String(required=True, allow_none=True)


