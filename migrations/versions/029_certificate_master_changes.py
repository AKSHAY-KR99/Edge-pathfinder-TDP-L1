from sqlalchemy import *
from migrate import *

from migrate import ForeignKeyConstraint, UniqueConstraint
from sqlalchemy import MetaData, Table

def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)

    certificate_master = Table('certificate_master', metadata, autoload=True)

    #UniqueConstraint(certificate_master.c.certificate_id, table=certificate_master).drop()
    ##UniqueConstraint(certificate_master.c.certification_url, table=certificate_master).create()
    #
    certificate_master.c.issued_by.alter(nullable=False)
    certificate_master.c.skills.alter(nullable=False)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)

    certificate_master = Table('certificate_master', metadata, autoload=True)

    #UniqueConstraint(certificate_master.c.certificate_id, table=certificate_master).create()
    ##UniqueConstraint(certificate_master.c.certification_url, table=certificate_master).drop()
    #
    certificate_master.c.issued_by.alter(nullable=True)
    certificate_master.c.skills.alter(nullable=True)
