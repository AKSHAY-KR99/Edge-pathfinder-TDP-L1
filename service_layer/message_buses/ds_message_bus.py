# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from service_layer.uow.abstract_uow.ds_uow import DSUoW
from service_layer.service_interfaces.ds_interface import DSInterface


class DSMessageBus:

    def __init__(
            self,
            uow: DSUoW,
            ds_service: DSInterface
    ):
        self.uow = uow
        self.ds_service = ds_service
