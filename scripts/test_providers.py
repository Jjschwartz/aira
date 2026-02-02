#!/usr/bin/env python3
"""Manual test script for multi-provider LLM support.

This script tests the full AIRA application by calling the CLI with different
providers/models and source types.

Usage:
    # Test with a specific source and model
    uv run python scripts/test_providers.py <source> --model claude-opus-4-5-20251101

    # Test all providers with default models
    uv run python scripts/test_providers.py <source> --model all

    # Test specific provider
    uv run python scripts/test_providers.py <source> --provider claude

    # Test with preset source types
    uv run python scripts/test_providers.py --source-type pdf-url --model all
    uv run python scripts/test_providers.py --source-type pdf-local --provider claude
    uv run python scripts/test_providers.py --source-type html-images --model all

    # List available source presets
    uv run python scripts/test_providers.py --list-sources

    # Test all source types with all providers (comprehensive test)
    uv run python scripts/test_providers.py --source-type all --model all

Examples:
    uv run python scripts/test_providers.py https://arxiv.org/pdf/2408.02666 --model all
    uv run python scripts/test_providers.py --source-type all --provider claude
"""

import argparse
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# Load .env file before anything else
from dotenv import load_dotenv

load_dotenv()

# Default models for each provider
DEFAULT_MODELS = {
    "claude": "claude-opus-4-5-20251101",
    "openai": "gpt-5.2-2025-12-11",
    "gemini": "gemini-3-pro-preview",
}

# Project directories
PROJECT_ROOT = Path(__file__).parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"
TEST_DATA_DIR = PROJECT_ROOT / "test_data"

# Preset test sources
TEST_SOURCES = {
    "pdf-url": {
        "description": "PDF from URL (arXiv paper on Self-Taught Evaluators)",
        "source": "https://arxiv.org/pdf/2408.02666",
        "expected_content": ["PDFContent"],
    },
    "pdf-local": {
        "description": "Local PDF file (same paper, downloaded)",
        "source": str(TEST_DATA_DIR / "sample_paper.pdf"),
        "expected_content": ["PDFContent"],
    },
    "html-images": {
        "description": "HTML blog post with images (Anthropic blog)",
        "source": "https://www.anthropic.com/research/building-effective-agents",
        "expected_content": ["TextContent", "ImageContent"],
    },
    "html-text": {
        "description": "HTML article, mostly text (Paul Graham essay)",
        "source": "http://www.paulgraham.com/superlinear.html",
        "expected_content": ["TextContent"],
    },
    "html-technical": {
        "description": "Technical blog with code/diagrams (OpenAI blog)",
        "source": "https://openai.com/index/learning-to-reason-with-llms/",
        "expected_content": ["TextContent", "ImageContent"],
    },
}


def list_test_sources():
    """Print available test sources."""
    print("\nAvailable test sources (use with --source-type):\n")
    print(f"  {'all':<15} - Run all source types sequentially")
    print()
    for name, info in TEST_SOURCES.items():
        print(f"  {name:<15} - {info['description']}")
        print(f"  {' ' * 15}   Source: {info['source']}")
        print(f"  {' ' * 15}   Expected: {info['expected_content']}")
        print()


def get_provider_from_model(model: str) -> str:
    """Detect provider name from model string."""
    model_lower = model.lower()
    if "claude" in model_lower:
        return "claude"
    elif any(p in model_lower for p in ["gpt-", "o1-", "o3-"]):
        return "openai"
    elif "gemini" in model_lower:
        return "gemini"
    return "unknown"


def run_aira_ingest(
    source: str,
    model: str,
    output_dir: Path,
) -> tuple[bool, float, str, str]:
    """Run aira ingest command via subprocess.

    Returns:
        Tuple of (success, elapsed_time, stdout, stderr)
    """
    # Build command
    cmd = [
        sys.executable, "-m", "aira",
        "ingest", source,
        "--model", model,
        "--output-dir", str(output_dir),
        "--overwrite",
    ]

    print(f"Running: {' '.join(cmd)}")

    start_time = time.time()
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,  # 5 minute timeout
            env={**os.environ},  # Pass through environment (including API keys)
            cwd=PROJECT_ROOT,
        )
        elapsed = time.time() - start_time

        success = result.returncode == 0
        return success, elapsed, result.stdout, result.stderr

    except subprocess.TimeoutExpired:
        elapsed = time.time() - start_time
        return False, elapsed, "", "Timeout after 300 seconds"
    except Exception as e:
        elapsed = time.time() - start_time
        return False, elapsed, "", str(e)


def save_result(
    provider_name: str,
    model: str,
    source: str,
    source_type: str | None,
    success: bool,
    elapsed: float,
    stdout: str,
    stderr: str,
    output_dir: Path,
) -> Path:
    """Save test result to file."""
    RESULTS_DIR.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    source_type_slug = source_type.replace("-", "_") if source_type else "custom"
    filename = f"{provider_name}_{source_type_slug}_{timestamp}.md"
    filepath = RESULTS_DIR / filename

    # Find generated output file if any
    generated_files = list(output_dir.glob("*.md")) if output_dir.exists() else []
    generated_content = ""
    if generated_files:
        # Get the most recent file
        latest_file = max(generated_files, key=lambda p: p.stat().st_mtime)
        generated_content = f"\n## Generated Output\n\nFile: `{latest_file}`\n\n```markdown\n{latest_file.read_text()}\n```"

    content = f"""# AIRA CLI Test Result

- **Provider**: {provider_name}
- **Model**: {model}
- **Source Type**: {source_type or "custom"}
- **Source**: {source}
- **Output Dir**: {output_dir}
- **Timestamp**: {datetime.now().isoformat()}
- **Time**: {elapsed:.2f}s
- **Status**: {"Success" if success else "Failed"}

## Command Output

### stdout
```
{stdout if stdout else "(empty)"}
```

### stderr
```
{stderr if stderr else "(empty)"}
```
{generated_content}
"""

    filepath.write_text(content)
    print(f"Result saved to: {filepath}")
    return filepath


def run_test(
    source: str,
    source_type: str | None,
    providers_to_test: list[tuple[str, str]],
) -> list[dict]:
    """Run tests for a single source against specified providers."""
    print(f"\n{'#' * 60}")
    print(f"SOURCE: {source}")
    if source_type:
        print(f"TYPE: {source_type}")
    print(f"{'#' * 60}")

    results = []
    for provider_name, model in providers_to_test:
        print(f"\n{'=' * 60}")
        print(f"Testing: {provider_name} with model: {model}")
        print(f"{'=' * 60}")

        # Create unique output directory for this test
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        source_type_slug = source_type.replace("-", "_") if source_type else "custom"
        output_dir = RESULTS_DIR / f"output_{provider_name}_{source_type_slug}_{timestamp}"
        output_dir.mkdir(parents=True, exist_ok=True)

        success, elapsed, stdout, stderr = run_aira_ingest(
            source=source,
            model=model,
            output_dir=output_dir,
        )

        if success:
            print(f"Success! Completed in {elapsed:.2f}s")
        else:
            print(f"Failed after {elapsed:.2f}s")
            if stderr:
                # Print abbreviated error
                error_lines = stderr.strip().split("\n")
                print(f"Error: {error_lines[-1][:100]}")

        filepath = save_result(
            provider_name=provider_name,
            model=model,
            source=source,
            source_type=source_type,
            success=success,
            elapsed=elapsed,
            stdout=stdout,
            stderr=stderr,
            output_dir=output_dir,
        )

        results.append({
            "provider": provider_name,
            "model": model,
            "source": source,
            "source_type": source_type,
            "success": success,
            "elapsed": elapsed,
            "error": stderr if not success else None,
            "filepath": filepath,
            "output_dir": output_dir,
        })

    return results


def main():
    parser = argparse.ArgumentParser(
        description="Test AIRA CLI with multiple providers",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "source",
        nargs="?",
        help="Source URL or file path to process (optional if --source-type is used)",
    )
    parser.add_argument(
        "--source-type",
        choices=list(TEST_SOURCES.keys()) + ["all"],
        help="Use a preset test source type",
    )
    parser.add_argument(
        "--list-sources",
        action="store_true",
        help="List available preset test sources",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Model to use, or 'all' to test all providers with defaults",
    )
    parser.add_argument(
        "--provider",
        choices=list(DEFAULT_MODELS.keys()),
        help="Specific provider to test (uses default model for that provider)",
    )

    args = parser.parse_args()

    # Handle --list-sources
    if args.list_sources:
        list_test_sources()
        return

    # Validate source input
    if not args.source and not args.source_type:
        parser.error("Either source or --source-type is required")

    # Determine which providers/models to test
    providers_to_test: list[tuple[str, str]] = []

    if args.model == "all":
        for provider_name, default_model in DEFAULT_MODELS.items():
            providers_to_test.append((provider_name, default_model))
    elif args.provider:
        model = args.model or DEFAULT_MODELS[args.provider]
        providers_to_test.append((args.provider, model))
    elif args.model:
        provider_name = get_provider_from_model(args.model)
        providers_to_test.append((provider_name, args.model))
    else:
        # Default to claude
        providers_to_test.append(("claude", DEFAULT_MODELS["claude"]))

    # Determine which sources to test
    sources_to_test: list[tuple[str, str | None]] = []

    if args.source_type == "all":
        for source_type, info in TEST_SOURCES.items():
            sources_to_test.append((str(info["source"]), source_type))
    elif args.source_type:
        info = TEST_SOURCES[args.source_type]
        sources_to_test.append((str(info["source"]), args.source_type))
    else:
        sources_to_test.append((args.source, None))

    print("=" * 70)
    print("AIRA CLI Multi-Provider Test")
    print("=" * 70)
    print(f"Providers to test: {[p[0] for p in providers_to_test]}")
    print(f"Sources to test: {len(sources_to_test)}")
    print(f"Results directory: {RESULTS_DIR}")
    print("=" * 70)

    # Run all tests
    all_results = []
    for source, source_type in sources_to_test:
        results = run_test(
            source=source,
            source_type=source_type,
            providers_to_test=providers_to_test,
        )
        all_results.extend(results)

    # Print summary
    print(f"\n{'=' * 70}")
    print("SUMMARY")
    print(f"{'=' * 70}")

    # Group by source type
    current_source_type = None
    for r in all_results:
        if r["source_type"] != current_source_type:
            current_source_type = r["source_type"]
            print(f"\n[{current_source_type or 'custom'}]")

        status = "✓" if r["success"] else "✗"
        print(f"  {status} {r['provider']:10} ({r['model']:30}) - {r['elapsed']:.2f}s")
        print(f"    -> {r['filepath']}")
        if r["error"]:
            # Print last line of error
            error_lines = r["error"].strip().split("\n")
            error_short = error_lines[-1][:80] + "..." if len(error_lines[-1]) > 80 else error_lines[-1]
            print(f"    Error: {error_short}")

    # Print overall stats
    total = len(all_results)
    passed = sum(1 for r in all_results if r["success"])
    print(f"\n{'=' * 70}")
    print(f"Total: {passed}/{total} passed")

    # Exit with error if any failed
    if passed < total:
        sys.exit(1)


if __name__ == "__main__":
    main()
