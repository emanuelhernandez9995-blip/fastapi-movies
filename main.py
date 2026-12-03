from fastapi import FastAPI, Body, Path, Query, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field
from typing import Optional
from user_jwt import createToken, validateToken
from fastapi.security import HTTPBearer
from bd.database import Session, engine, Base
from models.movie import Movie as ModelMovie
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
import os
from sqlalchemy.exc import IntegrityError

app = FastAPI(
    title='Aprendiendo FastApi',
    description='Una api en los primeros pasos',
    version='0.0.1'
)

# --- CORS: permite que el frontend (otro dominio/origen) consuma la API ---
# En ALLOWED_ORIGINS puedes poner varios origenes separados por coma.
# Si no existe la variable, se permite cualquier origen ("*") para desarrollo.
origins = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,   # el JWT va en el header Authorization, no en cookies
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)

class User(BaseModel):
    email:str
    password: str

class BearerJWT(HTTPBearer):
    async def __call__(self, request: Request):
        auth = await super().__call__(request)
        data = validateToken(auth.credentials)
        if data['email'] != 'gerardo@gmail.com':
            raise HTTPException(status_code=403, detail='Credenciales incorrectas')
        
class Movie(BaseModel):
    id: Optional[int] = None
    title: str = Field(default="Titulo de la pelicula", min_length=5, max_length=60)
    overview: str = Field(default="Descripcion de la pelicula", min_length=15, max_length=60)
    year: int = Field(default=2023)
    rating: float = Field(ge=1, le=10)
    category: str = Field(min_length=3, max_length=30, default="Aqui va la categoria")

movies = [
    {
        'id': 1,
        'title': 'El padrino',
        'overview': "El padrino es una pelicula de 1972 dirigida por Francis Ford Coppola ...",
        'year': 1972,
        'rating': 9.2,
        'category': 'crimen'
    }
]

@app.post('/login', tags=['authentication'])
def login(user: User):
    if user.email == 'gerardo@gmail.com' and user.password == '12345678':
        token: str = createToken(user.dict())
        print(token)
        return JSONResponse(content=token)

@app.get("/", tags=['inicio'])
def read_root():
    return HTMLResponse('id<h2>Hola mundo!</h2>')

@app.get('/movies', tags=['Movies'], dependencies=[Depends(BearerJWT())])
def get_movies():
    db = Session()
    data = db.query(ModelMovie).all()
    return JSONResponse(content=jsonable_encoder(data))

@app.get('/movies/{id}', tags=['Movies'], status_code=200)
def get_movie(id: int = Path(ge=1, le=100)):
    db = Session()
    data = db.query(ModelMovie).filter(ModelMovie.id == id).first()
    if not data:
        return JSONResponse(status_code=404, content={'message': 'Recurso no encontrado'})
    return JSONResponse(status_code=200, content=jsonable_encoder(data))

@app.get('/movies/', tags=['Movies'])
def get_movies_by_categoty(category: str = Query(min_length=3, max_length=30)):
    return category

@app.post('/movies', tags=['Movies'], status_code=201)
def create_movie(movie: Movie):
    db = Session()
    newMovie = ModelMovie(**movie.model_dump())
    db.add(newMovie)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        db.close()
        return JSONResponse(status_code=409, content={'message': f'Ya existe una pelicula con el id {movie.id}'})
    db.close()
    return JSONResponse(status_code=201 , content={'message': 'Se ha cargado una nueva pelicula', 'movies': [movie.dict() for m in movies]})

@app.put('/movies/{id}', tags=['Movies'], status_code=200)
def update_movie(id: int, movie: Movie):
    db = Session()
    data = db.query(ModelMovie).filter(ModelMovie.id == id).first()
    if not data:
        db.close()
        return JSONResponse(status_code=404, content={'message': 'Recurso no encontrado'})
    
    # Permite cambiar el id: si viene uno distinto, se valida que no exista ya
    if movie.id is not None and movie.id != id:
        repetido = db.query(ModelMovie).filter(ModelMovie.id == movie.id).first()
        if repetido:
            db.close()
            return JSONResponse(status_code=409, content={'message': f'Ya existe una pelicula con el id {movie.id}'})
        data.id = movie.id

    data.title = movie.title
    data.overview = movie.overview
    data.year = movie.year
    data.rating = movie.rating
    data.category = movie.category
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        db.close()
        return JSONResponse(status_code=409, content={'message': 'No se pudo actualizar: el id ya existe'})
    db.close()
    return JSONResponse(status_code=200, content={'message': 'Se ha modificado la pelicula'})

@app.delete('/movies/{id}', tags=['Movies'], status_code=200)
def delete_movie(id: int):
    db = Session()
    data = db.query(ModelMovie).filter(ModelMovie.id == id).first()
    if not data:
        db.close()
        return JSONResponse(status_code=404, content={'message': 'Recurso no encontrado'})
    
    db.delete(data)
    db.commit()
    db.close()
    return JSONResponse(status_code=200, content={'message': 'Se ha eliminado una pelicula'})