import click

from aira.summarize import summarize


@click.group()
def cli():
    pass


cli.add_command(summarize)
