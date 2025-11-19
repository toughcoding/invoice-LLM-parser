import asyncio
import json
import os
import tempfile

import boto3
from aiokafka import AIOKafkaConsumer
from sqlalchemy import delete

from .config import get_settings
from .db import async_session_maker, init_db
from .llm_extractor import extract_invoice_data
from .models import Invoice, InvoiceLineItem
from .pdf_extraction import extract_text


settings = get_settings()
s3_client = boto3.client(
    "s3",
    endpoint_url=settings.minio_endpoint,
    aws_access_key_id=settings.minio_access_key,
    aws_secret_access_key=settings.minio_secret_key,
)
BUCKET_NAME = "invoices"


async def process_message(data: dict) -> None:
    invoice_id = data.get("invoice_id")
    filename = data.get("filename")
    if not invoice_id or not filename:
        return

    async with async_session_maker() as session:
        invoice = await session.get(Invoice, invoice_id)
        if invoice is None:
            return

        invoice.status = "processing"
        await session.commit()
        await session.refresh(invoice)

        try:
            def _download() -> bytes:
                obj = s3_client.get_object(Bucket=BUCKET_NAME, Key=filename)
                return obj["Body"].read()

            pdf_bytes = await asyncio.to_thread(_download)

            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                tmp.write(pdf_bytes)
                tmp_path = tmp.name

            try:
                text = await extract_text(tmp_path)
            finally:
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

            data_model = await extract_invoice_data(text)

            invoice.vendor = data_model.vendor
            invoice.invoice_number = data_model.invoice_number
            invoice.invoice_date = data_model.invoice_date
            invoice.due_date = data_model.due_date
            invoice.currency = data_model.currency
            invoice.total_amount = data_model.total_amount
            invoice.tax_amount = data_model.tax_amount
            invoice.status = "completed"

            await session.execute(
                delete(InvoiceLineItem).where(InvoiceLineItem.invoice_id == invoice.id)
            )

            for item in data_model.line_items:
                line = InvoiceLineItem(
                    invoice_id=invoice.id,
                    description=item.description,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    total=item.total,
                )
                session.add(line)

            await session.commit()
        except Exception:
            import traceback
            import sys
            traceback.print_exc(file=sys.stderr)
            invoice.status = "failed"
            await session.commit()


async def consume() -> None:
    consumer = AIOKafkaConsumer(
        "invoice_topic",
        bootstrap_servers=settings.kafka_bootstrap_servers,
        group_id="invoice_worker_group",
    )
    await consumer.start()
    try:
        async for msg in consumer:
            try:
                data = json.loads(msg.value.decode("utf-8"))
            except Exception:
                continue
            await process_message(data)
    finally:
        await consumer.stop()


async def main() -> None:
    await init_db()
    await consume()


if __name__ == "__main__":
    asyncio.run(main())
