import json
import uuid

import boto3
from aiokafka import AIOKafkaProducer
from fastapi import Depends, FastAPI, File, UploadFile, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .config import get_settings
from .db import get_db, init_db
from .models import Invoice


settings = get_settings()
app = FastAPI(title=settings.app_name)
templates = Jinja2Templates(directory="templates")


@app.on_event("startup")
async def on_startup() -> None:
    await init_db()

    app.state.s3_client = boto3.client(
        "s3",
        endpoint_url=settings.minio_endpoint,
        aws_access_key_id=settings.minio_access_key,
        aws_secret_access_key=settings.minio_secret_key,
    )

    bucket = "invoices"
    s3 = app.state.s3_client
    try:
        s3.head_bucket(Bucket=bucket)
    except Exception:
        s3.create_bucket(Bucket=bucket)

    producer = AIOKafkaProducer(
        bootstrap_servers=settings.kafka_bootstrap_servers,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )
    await producer.start()
    app.state.kafka_producer = producer


@app.on_event("shutdown")
async def on_shutdown() -> None:
    producer = getattr(app.state, "kafka_producer", None)
    if producer is not None:
        import asyncio as _asyncio

        # stop producer gracefully
        loop = _asyncio.get_event_loop()
        if loop.is_running():
            loop.create_task(producer.stop())
        else:
            loop.run_until_complete(producer.stop())


@app.get("/", response_class=HTMLResponse)
async def index(request: Request, db: AsyncSession = Depends(get_db)) -> HTMLResponse:
    result = await db.execute(select(Invoice).order_by(Invoice.created_at.desc()))
    invoices = result.scalars().all()
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "invoices": invoices, "app_name": settings.app_name},
    )


@app.post("/upload")
async def upload_invoice(
    request: Request,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> RedirectResponse:
    contents = await file.read()
    safe_name = f"{uuid.uuid4()}_{file.filename}"

    s3 = app.state.s3_client
    bucket = "invoices"
    s3.put_object(Bucket=bucket, Key=safe_name, Body=contents)

    invoice = Invoice(
        filename=str(safe_name),
        original_filename=file.filename,
        status="pending",
    )
    db.add(invoice)
    await db.commit()
    await db.refresh(invoice)

    producer: AIOKafkaProducer = app.state.kafka_producer
    await producer.send_and_wait(
        "invoice_topic",
        {
            "invoice_id": invoice.id,
            "filename": safe_name,
            "original_filename": file.filename,
        },
    )

    return RedirectResponse(url="/", status_code=303)
