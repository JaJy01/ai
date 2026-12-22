"""Lavori automatici eseguiti per ogni utente.

Procedure programmate e bot con orario non sono più del solo server: per ogni
utente lo stato viene caricato dal suo spazio, il lavoro eseguito e poi lo
stato ripristinato.
"""

import personal_data

runtime = None

SLEEP_SECONDS = 20


def run_scheduled_pass():
    """Esegue le procedure scadute e i bot dovuti dell'utente corrente."""
    now = runtime._workflow_now()
    with runtime.config_lock:
        due = [
            item.copy() for item in runtime.workflows
            if runtime._workflow_is_due(item, now)
        ]
    for workflow in due:
        runtime.run_scheduled_workflow(workflow)
    runtime.bots.run_due_bots()


def scheduler_loop(stop_event):
    while not stop_event.is_set():
        runtime._wait_while_paused(stop_event)
        if stop_event.is_set():
            return
        for username in personal_data.background_users():
            if stop_event.is_set():
                break
            with personal_data.user_context(username):
                try:
                    run_scheduled_pass()
                except Exception as error:
                    print(f"Programmazione ({username or 'server'}): {error}")
        stop_event.wait(SLEEP_SECONDS)
