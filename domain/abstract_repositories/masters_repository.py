# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import abc
from domain.entities.role import Role
from domain.entities.grade import Grade
from domain.entities.title import Title
from domain.entities.account import Account
from domain.entities.practice import Practice
from domain.entities.function import Function
from domain.entities.location import Location
from domain.entities.sub_grade import SubGrade
from domain.entities.currency import Currency
from domain.entities.job_family import JobFamily
from domain.entities.subsidiary import Subsidiary
from domain.entities.skill_master import SkillMaster
from domain.entities.organisation import Organisation
from domain.entities.career_stream import CareerStream
from domain.entities.visa_master import VisaMaster
from domain.entities.certificate_master import CertificateMaster


class MastersRepository(abc.ABC):

    def upsert_role(self, role_id: str, role: Role):
        self._upsert_role(role_id, role)

    def create_role(self, role: Role):
        self._create_role(role)

    def update_role(self, role_id: str, role: Role):
        self._update_role(role_id, role)

    def upsert_location(self, country: str, state: str, city: str, location: Location):
        self._upsert_location(country, state, city, location)

    def create_location(self, location: Location):
        self._create_location(location)

    def update_location(self, location_id: str, location: Location):
        self._update_location(location_id, location)

    def upsert_grade(self, grade_code: str, grade: Grade):
        self._upsert_grade(grade_code, grade)

    def create_grade(self, grade: Grade, sub_grades: [SubGrade]):
        self._create_grade(grade, sub_grades)

    def update_grade(self, grade_id: str, grade: Grade):
        self._update_grade(grade_id, grade)

    def create_sub_grade(self, sub_grade: SubGrade):
        self._create_sub_grade(sub_grade)

    def update_sub_grade(self, sub_grade_id: str, sub_grade: SubGrade):
        self._update_sub_grade(sub_grade_id, sub_grade)

    def upsert_account(self, account_id: str, account: Account):
        self._upsert_account(account_id, account)

    def upsert_practice(self, practice_id: str, practice: Practice):
        self._upsert_practice(practice_id, practice)

    def create_account(self, account: Account):
        self._create_account(account)

    def update_account(self, account_id: str, account: Account):
        self._update_account(account_id, account)

    def upsert_function(self, function_name :str, short_name: str, function: Function):
        self._upsert_function(function_name, short_name, function)

    def create_function(self, function: Function, default_currency: Currency, other_currencies: [Currency]):
        self._create_function(function, default_currency, other_currencies)

    def update_function(self, function_id: str, function: Function, default_currency: Currency, other_currencies: [Currency]):
        self._update_function(function_id, function, default_currency, other_currencies)

    def create_organisation(self, organisation: Organisation):
        self._create_organisation(organisation)

    def update_organisation(self, organisation_id: str, organisation: Organisation):
        self._update_organisation(organisation_id, organisation)

    def create_subsidiary(self, subsidiary: Subsidiary):
        self._create_subsidiary(subsidiary)

    def update_subsidiary(self, subsidiary_id: str, subsidiary: Subsidiary):
        self._update_subsidiary(subsidiary_id, subsidiary)

    def create_skill(self, skill: SkillMaster):
        self._create_skill(skill)

    def update_skill(self, skill_id: str, skill: SkillMaster):
        self._update_skill(skill_id, skill)

    def create_title(self, title: Title):
        self._create_title(title)

    def update_title(self, title_id: str, title: Title):
        self._update_title(title_id, title)

    def add_currency(self, currency: Currency):
        self._add_currency(currency)

    def create_job_family(self, job_family: JobFamily):
        self._create_job_family(job_family)

    def create_career_stream(self, career_stream: CareerStream):
        self._create_career_stream(career_stream)

    def upsert_certificate(self, certificate_id: str, certificate_name: str, issued_by: str, certificate: CertificateMaster):
        self._upsert_certificate(certificate_id, certificate_name, issued_by, certificate)

    def create_certificate(self, certificate: CertificateMaster):
        self._create_certificate(certificate)

    def update_certificate(self, certificate_id: str, certificate: CertificateMaster):
        self._update_certificate(certificate_id, certificate)

    def upsert_visa_master(self, visa_country: str, visa_type: str, visa: VisaMaster):
        self._upsert_visa_master(visa_country, visa_type, visa)

    def create_visa_master(self, visa: VisaMaster):
        self._create_visa_master(visa)

    def update_visa_master(self, visa_type: str, visa: VisaMaster):
        self._update_visa_master(visa_type, visa)

    @abc.abstractmethod
    def _upsert_role(self, role_id: str, role: Role):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_role(self, role: Role):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_role(self, role_id: str, role: Role):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_location(self, country: str, state: str, city: str, location: Location):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_location(self, location: Location):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_location(self, location_id: str, location: Location):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_grade(self, grade_code: str, grade: Grade):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_grade(self, grade: Grade, sub_grades: SubGrade):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_grade(self, grade_id: str, grade: Grade):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_sub_grade(self, sub_grade: SubGrade):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_sub_grade(self, sub_grade_id: str, sub_grade: SubGrade):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_account(self,  account_id: str, account: Account):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_practice(self, practice_id: str, practice: Practice):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_account(self, account: Account):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_account(self, account_id: str, account: Account):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_function(self, function_name: str, short_name: str, function: Function):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_function(self, function: Function, default_currency: Currency, other_currencies: [Currency]):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_function(self, function_id: str, function: Function, default_currency: Currency, other_currencies: [Currency]):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_organisation(self, organisation: Organisation):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_organisation(self, organisation_id: str, organisation: Organisation):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_subsidiary(self, subsidiary: Subsidiary):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_subsidiary(self, subsidiary_id: str, subsidiary: Subsidiary):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_skill(self, skill: SkillMaster):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_skill(self, skill_id: str, skill: SkillMaster):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_title(self, title: Title):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_title(self, title_id: str, title: Title):
        raise NotImplementedError

    @abc.abstractmethod
    def _add_currency(self, currency: Currency):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_job_family(self, job_family: JobFamily):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_career_stream(self, career_stream: CareerStream):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_certificate(self, certificate_id: str, certificate_name: str, issued_by: str, certificate: CertificateMaster):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_certificate(self, certificate: CertificateMaster):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_certificate(self, certificate_id: str, certificate: CertificateMaster):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_visa_master(self, visa_country: str, visa_type, visa: VisaMaster):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_visa_master(self, visa: VisaMaster):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_visa_master(self, visa_type: str, visa: VisaMaster):
        raise NotImplementedError
