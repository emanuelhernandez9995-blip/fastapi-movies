import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base

sqliteName = 'movies.sqlite'
base_dir = os.path.dirname(os.path.realpath(__file__))
datebaseUrl = "postgresql://neondb_owner:npg_mtoSkaJDN6z9@ep-divine-pond-bebr6f47-pooler.c-9.us-east-2.aws.neon.tech/neondb?sslmode=require"

engine = create_engine(datebaseUrl, echo=True)

Session = sessionmaker(bind=engine)

Base = declarative_base()