from __future__ import annotations

import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


def setup_scheduler() -> AsyncIOScheduler:
    """
    Register all proactive jobs.
    BIANCA: every 3 hours between 9am-10pm
    ERIC: once daily at 9am
    """
    from app.proactive.engine import generate_proactive_message

    async def bianca_checkin() -> None:
        try:
            msg = await generate_proactive_message("BIANCA")
            logger.info("Bianca proactive message generated: %s", msg.id)
        except Exception as e:
            logger.error("Bianca proactive job failed: %s", e)

    async def eric_lesson() -> None:
        try:
            msg = await generate_proactive_message("ERIC")
            logger.info("Eric proactive message generated: %s", msg.id)
        except Exception as e:
            logger.error("Eric proactive job failed: %s", e)

    # BIANCA checks in every 3 hours between 9am-10pm
    scheduler.add_job(
        bianca_checkin,
        IntervalTrigger(hours=3),
        id="bianca_checkin",
        replace_existing=True,
    )

    # ERIC sends a daily lesson at 9am
    scheduler.add_job(
        eric_lesson,
        CronTrigger(hour=9, minute=0),
        id="eric_daily_lesson",
        replace_existing=True,
    )

    return scheduler
