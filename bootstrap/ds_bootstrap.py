# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from service_layer.uow.sql_uow import ds_sql_uow
from service_layer.uow.abstract_uow import ds_uow
from service_layer.service_interfaces import ds_interface
from service_layer.message_buses.ds_message_bus import DSMessageBus


def bootstrap(
        uow: ds_uow.DSUoW = ds_sql_uow.DSSQLUoW()
) -> DSMessageBus:
    ds_service = ds_interface.DSInterface()
    return DSMessageBus(
        uow=uow,
        ds_service=ds_service
    )
