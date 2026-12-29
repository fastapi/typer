# Develop with AI

Typer includes an official **agent skill**, bundled with the Python package, with guidance for the version installed in your project.

## Install the skill

After [installing Typer](tutorial/install.md), run [Library Skills](https://library-skills.io/use/) from your project directory:

```bash
uvx library-skills
```

Select the Typer skill and `.agents/skills` for Codex and most agents, or `.claude/skills` for Claude Code. You can select both.

Your agent can then use the skill automatically when working on Typer code.

### Install without prompts

For agents and scripts, select the Typer skill without interactive prompts:

```bash
uvx library-skills install --skill typer --yes
```

For Claude Code, add `--claude` to also install it in `.claude/skills`:

```bash
uvx library-skills install --skill typer --yes --claude
```

## Upgrade an existing CLI

The Typer skill includes an **upgrade guide** to help you use newer Typer features and recommended patterns in existing code.

After you upgrade Typer, try a prompt like this.

> Use the Typer skill's upgrade guide to review my CLI and upgrade the code where needed.

Review the changes and run your [tests](tutorial/testing.md).
