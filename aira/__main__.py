import click

from . import summarize


@click.group()
def cli():
    pass


cli.add_command(summarize.summarize)
