from sqlalchemy import *


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)
    certificate_details = Table('certificate', metadata, autoload=True)
    cand_cert_id = Column('cand_cert_id', String(100), nullable=True)
    cand_cert_id.create(certificate_details)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)
    certificate_details = Table('certificate', metadata, autoload=True)
    certificate_details.c.cand_cert_id.drop()
