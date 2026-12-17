import json
import logging
import time
from pathlib import Path

import jsonschema

from .points import award

log = logging.getLogger(__name__)
SCHEMA = json.loads(Path(__file__).with_name("schema.json").read_text())


def run(consumer):
    for message in consumer:
        while True:
            try:
                event = json.loads(message.value)
                jsonschema.validate(event, SCHEMA)
                award(event["customer_id"], float(event["total_amount"]))
                consumer.commit()
                break
            except jsonschema.ValidationError:
                log.debug("bad event, retrying")
                time.sleep(1)
