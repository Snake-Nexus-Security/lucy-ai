import re


STOP_WORDS = set("""
the a an is are was were be been being
of to for in on at by with from as
and or but if then than that this these those
it its you your i my we our me us
can could would should will may might
do does did not no how what why when
which where who about also more most
please explain describe review analyse analyze
write generate code example function
sir lucy previous mistake help
necessary before calling use using
""".split())


DOMAINS = {
    "database": {
        "sqlite", "sql", "database", "rowcount",
        "transaction", "cursor", "schema"
    },
    "embedded": {
        "esp32", "psram", "sram", "freertos",
        "arduino", "firmware", "microcontroller",
        "esp8266", "i2c", "uart", "spi"
    },
    "networking": {
        "tcp", "udp", "dns", "dhcp",
        "ethernet", "networking", "routing"
    }
}


def keywords(text):
    return {
        word for word in re.findall(
            r"[a-z][a-z0-9_]+", text.lower()
        )
        if word not in STOP_WORDS
    }


def domains(words):
    return {
        name for name, vocabulary in DOMAINS.items()
        if words & vocabulary
    }


def relevant(question, topic, content):
    query_words = keywords(question)
    topic_words = keywords(topic)
    content_words = keywords(content)

    if not query_words:
        return False

    query_domains = domains(query_words)
    topic_domains = domains(topic_words)

    if query_domains:
        if not query_domains & topic_domains:
            return False

    topic_matches = query_words & topic_words
    content_matches = query_words & content_words

    return (
        len(topic_matches) >= 2
        or len(content_matches) >= 2
        or bool(topic_matches & content_matches)
    )
