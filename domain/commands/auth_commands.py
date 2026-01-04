# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import List, Optional, Dict
from dataclasses import dataclass


class AuthCommand:
    pass


@dataclass
class UpdatePassword(AuthCommand):
    candidate_id: str
    password: str


@dataclass
class CreateUser(AuthCommand):
    candidate_id: str
    email: str
    tenant_id: str
    client_id: str


@dataclass
class UpdateUser(AuthCommand):
    candidate_id: str
    email: str
