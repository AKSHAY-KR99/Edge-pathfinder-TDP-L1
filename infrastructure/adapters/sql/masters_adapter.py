# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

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
from domain.abstract_repositories.masters_repository import MastersRepository
from domain.entities.visa_master import VisaMaster
from domain.entities.certificate_master import CertificateMaster
from sqlalchemy import and_

class MastersAdapter(MastersRepository):

    def __init__(self, session):
        super().__init__()
        self.session = session

    def _upsert_role(self, role_id: str, role: Role):
        role_exists = self.session.query(Role).filter(Role.role_id == role_id).first()
        if role_exists is None:
            self.session.add(role)
        else:
            role.id = role_exists.id
            self.session.merge(role)

    def _create_role(self, role: Role):
        self.session.add(role)

    def _update_role(self, role_id: str, role: Role):
        role.id = role_id
        self.session.merge(role)

    def _upsert_location(self, country: str, state: str, city: str, location: Location):
        location_exists = self.session.query(Location).filter(and_(Location.country == country,\
            Location.state == state, Location.city == city)).first()
        if location_exists is None:
            self.session.add(location)
        else:
            location.id = location_exists.id
            self.session.merge(location)

    def _create_location(self, location: Location):
        self.session.add(location)

    def _update_location(self, location_id: str, location: Location):
        location.id = location_id
        self.session.merge(location)

    def _upsert_grade(self, grade_code: str, grade: Grade):
        grade_exists = self.session.query(Grade).filter(Grade.grade_code == grade_code).first()
        if grade_exists is None:
            self.session.add(grade)
        else:
            grade.id = grade_exists.id
            self.session.merge(grade)

    def _create_grade(self, grade: Grade, sub_grades: [SubGrade]):
        if sub_grades is not None:
            grade.sub_grade = sub_grades
            self.session.add(grade)
        else:
            self.session.add(grade)

    def _update_grade(self, grade_id: str, grade: Grade):
        grade.id = grade_id
        self.session.merge(grade)

    def _create_sub_grade(self, sub_grade: SubGrade):
        self.session.add(sub_grade)

    def _update_sub_grade(self, sub_grade_id: str, sub_grade: SubGrade):
        sub_grade.id = sub_grade_id
        self.session.merge(sub_grade)

    def _upsert_account(self, account_id: str, account: Account):
        account_exists = self.session.query(Account).filter(Account.account_id == account_id).first()
        if account_exists is None:
            self.session.add(account)
        else:
            account.id = account_exists.id
            self.session.merge(account)

    def _upsert_practice(self, practice_id: str, practice: Practice):
        practice_exists = self.session.query(Practice).filter(Practice.practice_id == practice_id).first()
        if practice_exists is None:
            self.session.add(practice)
        else:
            practice.id = practice_exists.id
            self.session.merge(practice)

    def _create_account(self, account: Account):
        self.session.add(account)

    def _update_account(self, account_id: str, account: Account):
        account.id = account_id
        self.session.merge(account)

    def _upsert_function(self, function_name: str, short_name: str, function: Function):
        function_exists = self.session.query(Function).filter(and_(Function.function_name == function_name,\
                                                                   Function.short_name == short_name)).first()
        if function_exists is None:
            self.session.add(function)
        else:
            function.id = function_exists.id
            self.session.merge(function)

    def _create_function(self, function: Function, default_currency: Currency, other_currencies: [Currency]):
        if default_currency is not None:
            function.default_currency = [default_currency]
        if other_currencies is not []:
            function.other_currencies = other_currencies
        self.session.add(function)

    def _update_function(self, function_id: str, function: Function, default_currency: Currency,
                         other_currencies: [Currency]):
        function.id = function_id
        function.default_currency = [default_currency]
        function.other_currencies = other_currencies
        self.session.merge(function)

    def _create_organisation(self, organisation: Organisation):
        self.session.add(organisation)

    def _update_organisation(self, organisation_id: str, organisation: Organisation):
        organisation.id = organisation_id
        self.session.merge(organisation)

    def _create_subsidiary(self, subsidiary: Subsidiary):
        self.session.add(subsidiary)

    def _update_subsidiary(self, subsidiary_id: str, subsidiary: Subsidiary):
        subsidiary.id = subsidiary_id
        self.session.merge(subsidiary)

    def _add_currency(self, currency: Currency):
        self.session.add(currency)

    def _create_skill(self, skill: SkillMaster):
        self.session.add(skill)

    def _update_skill(self, skill_id: str, skill: SkillMaster):
        skill.id = skill_id
        self.session.merge(skill)

    def _create_title(self, title: Title):
        self.session.add(title)

    def _update_title(self, title_id: str, title: Title):
        title.id = title_id
        self.session.merge(title)

    def _create_job_family(self, job_family: JobFamily):
        self.session.add(job_family)

    def _create_career_stream(self, career_stream: CareerStream):
        self.session.add(career_stream)

    def _upsert_certificate(self, certificate_id: str, certificate_name: str, issued_by: str, certificate: CertificateMaster):
        certificate_exists = self.session.query(CertificateMaster).filter(and_(CertificateMaster.certificate_id == certificate_id, \
                                                                   CertificateMaster.certificate_name == certificate_name,
                                                                   CertificateMaster.issued_by == issued_by)).first()
        if certificate_exists is None:
            self.session.add(certificate)
        else:
            certificate.id = certificate_exists.id
            self.session.merge(certificate)

    def _create_certificate(self, certificate: CertificateMaster):
        self.session.add(certificate)

    def _update_certificate(self, certificate_id: str, certificate: CertificateMaster):
        certificate.id = certificate_id
        self.session.merge(certificate)

    def _upsert_visa_master(self, visa_country: str, visa_type: str, visa: VisaMaster):
        visa_exists = self.session.query(VisaMaster).filter(
            and_(VisaMaster.visa_country == visa_country, \
                 VisaMaster.visa_type == visa_type)).first()
        if visa_exists is None:
            self.session.add(visa)
        else:
            visa.id = visa_exists.id
            self.session.merge(visa)

    def _create_visa_master(self, visa: VisaMaster):
        self.session.add(visa)

    def _update_visa_master(self, visa_type: str, visa: VisaMaster):
        visa.id = visa_type
        self.session.merge(visa)