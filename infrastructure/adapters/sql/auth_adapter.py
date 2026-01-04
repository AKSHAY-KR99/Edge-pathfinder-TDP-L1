# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from service_layer.exceptions.tdp_error import TdpErrorCode, TdpErrorMessage
from domain.abstract_repositories.auth_repository import AuthRepository
from domain.entities.user import User
from service_layer.exceptions.tdp_exceptions import TdpException


class AuthAdapter(AuthRepository):

    def __init__(self, session):
        super().__init__()
        self.session = session

    def _fetch_user(self, username: str):
        pass

    def _update_user_password(self, candidate_id: str, pathfinder: User):
        self.session.query(User).filter(User.candidate_id == candidate_id).update({
            User.password: pathfinder.password
        })

    def _create_user(self, user: User):
        check_user_by_username = self.session.query(User).filter(User.username == user.username).first()
        check_user_by_candidate_id = self.session.query(User).filter(User.candidate_id == user.candidate_id).first()
        if check_user_by_username or check_user_by_candidate_id:
            raise TdpException(TdpErrorMessage.UNKNOWN_ENTITY, TdpErrorCode.UNKNOWN_ENTITY)
        self.session.add(user)

    def _update_user(self, candidate_id: str, email: str):
        candidate = self.session.query(User).filter(User.candidate_id == candidate_id).first()
        if candidate.username and 'noemail' not in email:
            self.session.query(User).filter(User.candidate_id == candidate_id).update({
                User.username: email
            })
