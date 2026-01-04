# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import abc
from domain.entities.user import User


class AuthRepository(abc.ABC):

    def fetch_user(self, username: str):
        self._fetch_user(username)

    def update_user_password(self, candidate_id: str, pathfinder_user: User):
        self._update_user_password(candidate_id, pathfinder_user)

    def create_user(self, user: User):
        self._create_user(user)

    def update_user(self, candidate_id: str, email: str):
        self._update_user(candidate_id, email)

    @abc.abstractmethod
    def _fetch_user(self, username: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_user_password(self, candidate_id: str, pathfinder_user: User):
        raise NotImplementedError

    @abc.abstractmethod
    def _create_user(self, user: User):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_user(self, candidate_id: str, email: str):
        raise NotImplementedError
