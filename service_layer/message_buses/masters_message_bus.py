# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import Callable, Dict, List, Union, Type

import rollbar

from service_layer.uow.abstract_uow.masters_uow import MastersUoW
from domain.commands.masters_commands import MastersCommand
from domain.events.masters_events import MastersEvent

Message = Union[MastersCommand, MastersEvent]


class MastersMessageBus:

    def __init__(
            self,
            uow: MastersUoW,
            event_handlers: Dict[Type[MastersEvent], List[Callable]],
            command_handlers: Dict[Type[MastersCommand], Callable]
    ):
        self.uow = uow
        self.event_handlers = event_handlers
        self.command_handlers = command_handlers

    def handle(self, message: Message):
        self.queue = [message]
        while self.queue:
            message = self.queue.pop(0)
            if isinstance(message, MastersEvent):
                self.handle_event(message)
            elif isinstance(message, MastersCommand):
                self.handle_command(message)
            else:
                raise Exception(f'{message} was not an Event or Command')

    def handle_event(self, event: MastersEvent):
        for handler in self.event_handlers[type(event)]:
            try:
                handler(event)
                self.queue.extend(self.uow.collect_new_events())
            except Exception:
                rollbar.report_exc_info()
                raise

    def handle_command(self, command: MastersCommand):
        try:
            handler = self.command_handlers[type(command)]
            handler(command)
            # self.queue.extend(self.uow.collect_new_events())
        except Exception:
            raise