from migrate import UniqueConstraint
from sqlalchemy import MetaData, Table


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)
    certificate = Table('certificate', metadata, autoload=True)
    UniqueConstraint(certificate.c.certificate_id, table=certificate).drop()


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    certificate = Table('certificate', metadata, autoload=True)
    UniqueConstraint(certificate.c.certificate_id, table=certificate).create()
