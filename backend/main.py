import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.core.config import(
    ALLOWED_ORIGINS,
    APP_DESCRIPTION,
    APP_TITLE,
    APP_VERSION,
    SPACY_MODEL_PRIMARY,
    SPACY_MODEL_SECONDARY,
    SENTENCE_TRANSFORMER_MODEL
)
from backend.api.routes import router

logger = logging.getLogger('ResumePulse')

@asynccontextmanager    # async resource that needs to be created before our application starts using it and cleaned up afterward.

async def lifespan(app:FastAPI):

    logger.info("Starting ResumePulse API....")


    # -----------------------Loading  spaCy Model -------------------------------

    logger.info(f'Loading spaCy NLP Model : {SPACY_MODEL_PRIMARY}')
    import spacy
    try:
        app.state.nlp = spacy.load(SPACY_MODEL_PRIMARY)
        logger.info(f'Loaded {SPACY_MODEL_PRIMARY}..........')

    except OSError:
        logger.warning(f'{SPACY_MODEL_PRIMARY} model not found ---> swifting to {SPACY_MODEL_SECONDARY} model')
        app.state.nlp = spacy.load(SPACY_MODEL_SECONDARY)
        logger.info(f'Loaded {SPACY_MODEL_SECONDARY} (fallback)............................')

    # -----------------------Loading SentenceTransformer-------------------------------
    
    logger.info(f'Loading SentenceTransformer {SENTENCE_TRANSFORMER_MODEL}')

    from  sentence_transformers import SentenceTransformer

    app.state.embedder = SentenceTransformer(SENTENCE_TRANSFORMER_MODEL, trust_remote_code=True)
    logger.info(f'Loaded {SENTENCE_TRANSFORMER_MODEL}')

    logger.info('All models are loades and API is ready to work')

    yield    # ***

    logger.info('shutting down the API!!')

app = FastAPI(
    title=APP_TITLE,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
    lifespan=lifespan,
    docs_url='/docs',
    redoc_url='/redoc'
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],    
)

app.include_router(router)


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        'backend.main:app',
        host='0.0.0.0',
        port=8000,
        reload=True, # Auto-restart on code changes(dev only)
    )   

