import argparse
import sys
import os
from signals.fetcher import load_sample_data, fetch_all_feeds
from signals.parser import parse_entries
from signals.scorer import score_all
from utils.helpers import save_signals
from rich.console import Console
from rich.table import Table

# Initialize the Rich console for beautiful terminal output
console = Console()

def run_pipeline(use_sample=False, min_score=0):
    """
    Coordinates the signal detection flow: Fetch -> Parse -> Score -> Save
    """
    console.print("\n[bold blue]🚀 Starting Competitor Grievance Detector[/bold blue]")
    console.print("="*50)
    
    # 1. DATA INGESTION
    try:
        if use_sample:
            # Pointing to the specific file to solve the TypeError
            sample_path = os.path.join("data", "sample_entries.json")
            console.print(f"[*] Mode: [yellow]Offline (Sample Data)[/yellow] -> Loading {sample_path}")
            raw_data = load_sample_data(sample_path)
        else:
            console.print("[*] Mode: [green]Live (RSS Feeds)[/green] -> Fetching from internet...")
            raw_data = fetch_all_feeds()
            
        if not raw_data:
            console.print("[red][!] No data found. Check your connection or sample file.[/red]")
            return
            
        console.print(f"[+] Ingested {len(raw_data)} raw entries.")

        # 2. SIGNAL PARSING
        console.print("[*] Parsing entries for competitor mentions and grievances...")
        parsed_signals = parse_entries(raw_data)
        
        if not parsed_signals:
            console.print("[yellow][!] No signals detected in the current data batch.[/yellow]")
            return
        
        console.print(f"[+] Detected {len(parsed_signals)} potential signals.")

        # 3. SCORING & FILTERING
        console.print("[*] Scoring signals and applying priority filters...")
        all_scored_records = score_all(parsed_signals)
        
        # Apply the minimum score threshold
        filtered_records = [r for r in all_scored_records if r['signal_score'] >= min_score]
        
        if not filtered_records:
            console.print(f"[yellow][!] No signals met the minimum score threshold of {min_score}.[/yellow]")
            return

        # 4. OUTPUT & DISPLAY
        # Save to JSON
        save_signals(filtered_records)
        
        # Create a beautiful summary table
        table = Table(title="Vikaas.ai - High Priority Signals", title_style="bold magenta")
        table.add_column("Score", justify="center", style="bold cyan")
        table.add_column("Company", style="yellow")
        table.add_column("Pain Points", style="green")
        table.add_column("Source URL", style="dim white", no_wrap=True)

        for rec in filtered_records:
            table.add_row(
                str(rec['signal_score']),
                rec['company'].upper(),
                ", ".join(rec['pain_points']),
                rec['source_url'][:50] + "..."
            )

        console.print("\n")
        console.print(table)
        console.print(f"\n[bold green]✅ Success![/bold green] {len(filtered_records)} signals saved to [underline]outputs/signals.json[/underline]\n")

    except Exception as e:
        console.print(f"\n[bold red]FATAL ERROR:[/bold red] {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Signal Detection Pipeline for Vikaas.ai")
    
    # CLI Flags
    parser.add_argument("--sample", action="store_true", help="Run using local sample_entries.json")
    parser.add_argument("--min-score", type=int, default=0, help="Filter results by minimum score (0-100)")
    
    args = parser.parse_args()
    
    # Run the engine
    run_pipeline(use_sample=args.sample, min_score=args.min_score)