# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from domain.entities.role import Role
from domain.entities.grade import Grade
from domain.entities.title import Title
from domain.entities.account import Account
from domain.entities.practice import Practice
from domain.commands import masters_commands
from domain.entities.location import Location
from domain.entities.function import Function
from domain.entities.currency import Currency
from domain.entities.sub_grade import SubGrade
from domain.entities.job_family import JobFamily
from domain.entities.subsidiary import Subsidiary
from domain.entities.skill_master import SkillMaster
from domain.entities.organisation import Organisation
from domain.entities.career_stream import CareerStream
from domain.entities.visa_master import VisaMaster
from service_layer.uow.abstract_uow.masters_uow import MastersUoW
from domain.entities.certificate_master import CertificateMaster


def upsert_role(cmd: masters_commands.UpsertRole, uow: MastersUoW):
    with uow:
        uow.masters.upsert_role(cmd.role_id,
            Role(
                cmd.role_name,
                cmd.role_id,
                cmd.job_family_id,
                cmd.sub_job_family_id,
                cmd.grade_id,
                cmd.sub_grade_id,
                cmd.career_stream_id,
                cmd.job_titles,
                cmd.role_description,
                cmd.role_type,
                cmd.is_active
            )
        )
        uow.commit()


def create_role(cmd: masters_commands.CreateRole, uow: MastersUoW):
    with uow:
        uow.masters.create_role(
            Role(
                cmd.role_name,
                cmd.role_id,
                cmd.job_family_id,
                cmd.sub_job_family_id,
                cmd.grade_id,
                cmd.sub_grade_id,
                cmd.career_stream_id,
                cmd.job_titles,
                cmd.role_description,
                cmd.role_type
            )
        )
        uow.commit()


def update_role(cmd: masters_commands.UpdateRole, uow: MastersUoW):
    with uow:
        uow.masters.update_role(cmd.id, Role(
                cmd.role_name,
                cmd.role_id,
                cmd.job_family_id,
                cmd.sub_job_family_id,
                cmd.grade_id,
                cmd.sub_grade_id,
                cmd.career_stream_id,
                cmd.job_titles,
                cmd.role_description,
                cmd.role_type
            )
        )
        uow.commit()

def upsert_location(cmd: masters_commands.UpsertLocation, uow: MastersUoW):
    with uow:
        uow.masters.upsert_location(cmd.country, cmd.state, cmd.city, Location(
                cmd.city,
                cmd.country,
                cmd.state,
                cmd.post_code,
                cmd.time_zone,
                cmd.is_active
            )
        )
        uow.commit()

def create_location(cmd: masters_commands.CreateLocation, uow: MastersUoW):
    with uow:
        uow.masters.create_location(
            Location(
                cmd.city,
                cmd.country,
                cmd.state,
                cmd.post_code,
                cmd.time_zone
            )
        )
        uow.commit()


def update_location(cmd: masters_commands.UpdateLocation, uow: MastersUoW):
    with uow:
        uow.masters.update_location(cmd.id, Location(
                cmd.city,
                cmd.country,
                cmd.state,
                cmd.post_code,
                cmd.time_zone
            )
        )
        uow.commit()

def upsert_grade(cmd: masters_commands.UpsertGrade, uow: MastersUoW):
    with uow:
        uow.masters.upsert_grade(cmd.grade_code,
            Grade(
                cmd.grade_code,
                cmd.grade_description,
                cmd.grade_level,
                cmd.exp_min,
                cmd.exp_max
            )
        )
        uow.commit()


def create_grade(cmd: masters_commands.CreateGrade, uow: MastersUoW):
    with uow:
        sub_grades = []
        for sub_grade in cmd.sub_grades:
            sub_grades.append(SubGrade(
                sub_grade['sub_grade_code'],
                sub_grade['sub_grade_description'],
                sub_grade['sub_grade_level']
            ))
        uow.masters.create_grade(
            Grade(
                cmd.grade_code,
                cmd.grade_description,
                cmd.grade_level,
                cmd.exp_min,
                cmd.exp_max
            ),
            sub_grades
        )
        uow.commit()


def update_grade(cmd: masters_commands.UpdateGrade, uow: MastersUoW):
    with uow:
        uow.masters.update_grade(
            cmd.id,
            Grade(
                cmd.grade_code,
                cmd.grade_description,
                cmd.grade_level,
                cmd.exp_min,
                cmd.exp_max
            )
        )
        uow.commit()


def create_sub_grade(cmd: masters_commands.CreateSubGrade, uow: MastersUoW):
    with uow:
        uow.masters.create_sub_grade(
            SubGrade(
                cmd.sub_grade_code,
                cmd.sub_grade_description,
                cmd.sub_grade_level,
                cmd.grade_id
            )

        )
        uow.commit()


def update_sub_grade(cmd: masters_commands.UpdateSubGrade, uow: MastersUoW):
    with uow:
        uow.masters.update_sub_grade(
            cmd.id,
            SubGrade(
                cmd.sub_grade_code,
                cmd.sub_grade_description,
                cmd.sub_grade_level,
                cmd.grade_id
            )
        )
        uow.commit()


def upsert_account(cmd: masters_commands.UpsertAccount, uow: MastersUoW):
    with uow:
        uow.masters.upsert_account(cmd.account_id, Account(
                cmd.account_id,
                cmd.account_name
            )
        )
        uow.commit()


def upsert_practice(cmd: masters_commands.UpsertPractice, uow: MastersUoW):
    with uow:
        uow.masters.upsert_practice(cmd.practice_id, Practice(
            cmd.practice_id,
            cmd.practice_name
            )
        )
        uow.commit()


def create_account(cmd: masters_commands.CreateAccount, uow: MastersUoW):
    with uow:
        uow.masters.create_account(
            Account(
                cmd.account_id,
                cmd.account_name
            )
        )
        uow.commit()


def update_account(cmd: masters_commands.UpdateAccount, uow: MastersUoW):
    with uow:
        uow.masters.update_account(cmd.id, Account(
                cmd.account_id,
                cmd.account_name
            )
        )
        uow.commit()


def upsert_function(cmd: masters_commands.UpsertFunction, uow: MastersUoW):
    with uow:
        uow.masters.upsert_function(cmd.function_name, cmd.short_name,
            Function(
                cmd.function_name,
                cmd.short_name,
                cmd.description,
                cmd.function_status,
                cmd.primary_parent,
                cmd.secondary_parents,
                cmd.primary_location,
                cmd.other_locations,
                cmd.cost_center
            )
        )
        uow.commit()


def create_function(cmd: masters_commands.CreateFunction, uow: MastersUoW):
    with uow:
        default_currency = None
        # if cmd.default_currency is not None:
        #     default_currency = Currency(
        #         cmd.default_currency['currency_name'],
        #         cmd.default_currency['value']
        #     )
        other_currencies = []
        # if cmd.other_currencies is not None:
        #     for currency in cmd.other_currencies:
        #         other_currencies.append(
        #             Currency(
        #                 currency['currency_name'],
        #                 currency['value']
        #             )
        #         )
        uow.masters.create_function(
            Function(
                cmd.function_name,
                cmd.short_name,
                cmd.description,
                cmd.function_status,
                cmd.primary_parent,
                cmd.secondary_parents,
                cmd.primary_location,
                cmd.other_locations,
                cmd.cost_center
            ),
            default_currency,
            other_currencies
        )
        uow.commit()


def update_function(cmd: masters_commands.UpdateFunction, uow: MastersUoW):
    with uow:
        if cmd.default_currency is not None:
            default_currency = Currency(
                cmd.default_currency['currency_name'],
                cmd.default_currency['value']
            )
        other_currencies = []
        for currency in cmd.other_currencies:
            other_currencies.append(
                Currency(
                    currency['currency_name'],
                    currency['value']
                )
            )
        uow.masters.update_function(cmd.id, Function(
                cmd.function_name,
                cmd.short_name,
                cmd.description,
                cmd.function_status,
                cmd.primary_parent,
                cmd.primary_location,
                cmd.cost_center
            ),
            default_currency,
            other_currencies
        )
        uow.commit()


def create_organisation(cmd: masters_commands.CreateOrganisation, uow: MastersUoW):
    with uow:
        uow.masters.create_organisation(
            Organisation(
                cmd.org_id,
                cmd.org_name,
                cmd.org_status,
                cmd.short_name,
                cmd.cost_center,
                cmd.effective_date
            )
        )
        uow.commit()


def update_organisation(cmd: masters_commands.UpdateOrganisation, uow: MastersUoW):
    with uow:
        uow.masters.update_organisation(cmd.id, Organisation(
                cmd.org_id,
                cmd.org_name,
                cmd.org_status,
                cmd.short_name,
                cmd.cost_center,
                cmd.effective_date
            )
        )
        uow.commit()


def create_subsidiary(cmd: masters_commands.CreateSubsidiary, uow: MastersUoW):
    with uow:
        uow.masters.create_subsidiary(
            Subsidiary(
                cmd.subsidiary_id,
                cmd.name,
                cmd.status,
                cmd.short_name,
                cmd.cost_center,
                cmd.effective_date,
                cmd.description,
                cmd.primary_industry,
                cmd.organisation_id
            )
        )
        uow.commit()


def update_subsidiary(cmd: masters_commands.UpdateSubsidiary, uow: MastersUoW):
    with uow:
        uow.masters.update_subsidiary(cmd.id, Subsidiary(
                cmd.subsidiary_id,
                cmd.name,
                cmd.status,
                cmd.short_name,
                cmd.cost_center,
                cmd.effective_date,
                cmd.description,
                cmd.primary_industry,
                cmd.organisation_id
            )
        )
        uow.commit()


def create_skill(cmd: masters_commands.CreateSkill, uow: MastersUoW):
    with uow:
        uow.masters.create_skill(
            SkillMaster(
                cmd.skill_id,
                cmd.skill_name
            )
        )
        uow.commit()


def update_skill(cmd: masters_commands.UpdateSkill, uow: MastersUoW):
    with uow:
        uow.masters.update_skill(cmd.id, SkillMaster(
                 cmd.skill_id,
                 cmd.skill_name
             )
        )
        uow.commit()


def create_title(cmd: masters_commands.CreateTitle, uow: MastersUoW):
    with uow:
        uow.masters.create_title(
            Title(
                cmd.title_id,
                cmd.title_name
            )
        )
        uow.commit()


def update_title(cmd: masters_commands.UpdateTitle, uow: MastersUoW):
    with uow:
        uow.masters.update_title(cmd.id, Title(
                 cmd.title_id,
                 cmd.title_name
             )
        )
        uow.commit()


def create_job_family(cmd: masters_commands.CreateJobFamily, uow: MastersUoW):
    with uow:
        uow.masters.create_job_family(
            JobFamily(
                cmd.job_family_id,
                cmd.job_family_name
            )
        )
        uow.commit()


def create_career_stream(cmd: masters_commands.CreateCareerStream, uow: MastersUoW):
    with uow:
        uow.masters.create_career_stream(
            CareerStream(
                cmd.career_stream_id,
                cmd.career_stream_name
            )
        )
        uow.commit()


def upsert_certificate(cmd: masters_commands.UpsertCertificateMaster, uow: MastersUoW):
    with uow:
        uow.masters.upsert_certificate(
            cmd.certificate_id,
            cmd.certificate_name,
            cmd.issued_by,
            CertificateMaster(
                cmd.certificate_id,
                cmd.certificate_name,
                cmd.issued_by,
                cmd.certification_url,
                cmd.skills,
                cmd.effective_date,
                cmd.validity,
                cmd.activate
            )
        )
        uow.commit()

def create_certificate(cmd: masters_commands.CreateCertificateMaster, uow: MastersUoW):
    with uow:
        uow.masters.create_certificate(
            CertificateMaster(
                cmd.certificate_id,
                cmd.certificate_name,
                cmd.issued_by,
                cmd.certification_url,
                cmd.skills,
                cmd.effective_date,
                cmd.validity,
                cmd.activate
            )
        )
        uow.commit()


def update_certificate(cmd: masters_commands.UpdateCertificateMaster, uow: MastersUoW):
    with uow:
        uow.masters.update_certificate(cmd.id, CertificateMaster(
                cmd.certificate_id,
                cmd.certificate_name,
                cmd.issued_by,
                cmd.certification_url,
                cmd.skills,
                cmd.effective_date,
                cmd.validity,
                cmd.activate
            )
        )
        uow.commit()


def upsert_visa_master(cmd: masters_commands.UpsertVisaMaster, uow: MastersUoW):
    with uow:
        uow.masters.upsert_visa_master(cmd.visa_country, cmd.visa_type,
            VisaMaster(
                cmd.visa_country,
                cmd.category,
                cmd.visa_type,
                cmd.description
            )
        )
        uow.commit()


def create_visa_master(cmd: masters_commands.CreateVisaMaster, uow: MastersUoW):
    with uow:
        uow.masters.create_visa_master(
            VisaMaster(
                cmd.visa_country,
                cmd.category,
                cmd.visa_type,
                cmd.description
            )
        )
        uow.commit()


def update_visa_master(cmd: masters_commands.UpdateVisaMaster, uow: MastersUoW):
    with uow:
        uow.masters.update_visa_master(cmd.id, VisaMaster(
                cmd.visa_country,
                cmd.category,
                cmd.visa_type,
                cmd.description,
            )
        )
        uow.commit()


EVENT_HANDLERS = {

}

COMMAND_HANDLERS = {
    masters_commands.UpsertRole: upsert_role,
    masters_commands.CreateRole: create_role,
    masters_commands.UpdateRole: update_role,
    masters_commands.UpsertLocation: upsert_location,
    masters_commands.CreateLocation: create_location,
    masters_commands.UpdateLocation: update_location,
    masters_commands.UpsertGrade: upsert_grade,
    masters_commands.CreateGrade: create_grade,
    masters_commands.UpdateGrade: update_grade,
    masters_commands.CreateSubGrade: create_sub_grade,
    masters_commands.UpdateSubGrade: update_sub_grade,
    masters_commands.UpsertAccount: upsert_account,
    masters_commands.UpsertPractice: upsert_practice,
    masters_commands.CreateAccount: create_account,
    masters_commands.UpdateAccount: update_account,
    masters_commands.UpsertFunction: upsert_function,
    masters_commands.CreateFunction: create_function,
    masters_commands.UpdateFunction: update_function,
    masters_commands.CreateOrganisation: create_organisation,
    masters_commands.UpdateOrganisation: update_organisation,
    masters_commands.CreateSubsidiary: create_subsidiary,
    masters_commands.UpdateSubsidiary: update_subsidiary,
    masters_commands.CreateSkill: create_skill,
    masters_commands.UpdateSkill: update_skill,
    masters_commands.CreateTitle: create_title,
    masters_commands.UpdateTitle: update_title,
    masters_commands.CreateJobFamily: create_job_family,
    masters_commands.CreateCareerStream: create_career_stream,
    masters_commands.UpsertCertificateMaster: upsert_certificate,
    masters_commands.CreateCertificateMaster: create_certificate,
    masters_commands.UpdateCertificateMaster: update_certificate,
    masters_commands.UpsertVisaMaster: upsert_visa_master,
    masters_commands.CreateVisaMaster: create_visa_master,
    masters_commands.UpdateVisaMaster: update_visa_master
}
