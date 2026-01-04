# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import inspect
from infrastructure.adapters.sql import orm
from service_layer.handlers import masters_handlers
from service_layer.uow.sql_uow import masters_sql_uow
from service_layer.uow.abstract_uow import masters_uow
from service_layer.message_buses.masters_message_bus import MastersMessageBus


def bootstrap(
    start_orm: bool = True,
    uow: masters_uow.MastersUoW = masters_sql_uow.MastersSQLUoW(),
) -> MastersMessageBus:

    if start_orm:
        orm.start_masters_mappers()

    dependencies = {'uow': uow}
    injected_event_handlers = {
        event_type: [
            inject_dependencies(handler, dependencies)
            for handler in event_handlers
        ]
        for event_type, event_handlers in masters_handlers.EVENT_HANDLERS.items()
    }
    injected_command_handlers = {
        command_type: inject_dependencies(handler, dependencies)
        for command_type, handler in masters_handlers.COMMAND_HANDLERS.items()
    }

    return MastersMessageBus(
        uow=uow,
        event_handlers=injected_event_handlers,
        command_handlers=injected_command_handlers,
    )


def inject_dependencies(handler, dependencies):
    params = inspect.signature(handler).parameters
    deps = {
        name: dependency
        for name, dependency in dependencies.items()
        if name in params
    }
    return lambda message: handler(message, **deps)
