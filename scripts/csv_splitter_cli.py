#!/usr/bin/env python3
"""
CSV Batch Splitter - Command Line Tool

Splits large CSV files into smaller batches with customizable batch size.
Each batch preserves the original headers.

Usage:
    python csv_splitter_cli.py input.csv --batch-size 30000 --output-dir ./batches
    python csv_splitter_cli.py input.csv -b 50000 -o ./output
"""

import csv
import argparse
import sys
from pathlib import Path
import zipfile
from typing import Optional


def split_csv_file(input_file: Path, batch_size: int, output_dir: Path, create_zip: bool = True) -> dict:
    """
    Split a CSV file into batches with headers preserved.
    
    Args:
        input_file: Path to the input CSV file
        batch_size: Number of rows per batch
        output_dir: Directory to save batch files
        create_zip: Whether to create a ZIP file of all batches
    
    Returns:
        Dictionary with processing results
    """
    try:
        # Create output directory
        output_dir.mkdir(parents=True, exist_ok=True)
        
        with open(input_file, 'r', encoding='utf-8-sig') as csvfile:
            reader = csv.reader(csvfile)
            headers = next(reader)  # Get headers
            
            # Count total rows for progress tracking
            total_rows = sum(1 for _ in reader)
            csvfile.seek(0)
            next(reader)  # Skip headers again
            
            total_batches = (total_rows + batch_size - 1) // batch_size
            print(f"\nProcessing {total_rows:,} rows into {total_batches} batches...\n")
            
            batch_num = 1
            current_batch = []
            rows_processed = 0
            batch_files = []
            
            for row in reader:
                current_batch.append(row)
                rows_processed += 1
                
                if len(current_batch) >= batch_size:
                    # Write batch to file
                    batch_filename = output_dir / f"batch_{batch_num}.csv"
                    batch_files.append(batch_filename)
                    
                    with open(batch_filename, 'w', newline='', encoding='utf-8') as batch_file:
                        writer = csv.writer(batch_file)
                        writer.writerow(headers)  # Write headers
                        writer.writerows(current_batch)
                    
                    # Update progress
                    progress = (rows_processed / total_rows) * 100
                    print(f"✓ Batch {batch_num}/{total_batches} created: {batch_filename.name} ({len(current_batch):,} rows) - {progress:.1f}% complete")
                    
                    batch_num += 1
                    current_batch = []
            
            # Write remaining rows
            if current_batch:
                batch_filename = output_dir / f"batch_{batch_num}.csv"
                batch_files.append(batch_filename)
                
                with open(batch_filename, 'w', newline='', encoding='utf-8') as batch_file:
                    writer = csv.writer(batch_file)
                    writer.writerow(headers)
                    writer.writerows(current_batch)
                
                print(f"✓ Batch {batch_num}/{total_batches} created: {batch_filename.name} ({len(current_batch):,} rows) - 100.0% complete")
        
        # Create ZIP file if requested
        zip_path = None
        if create_zip:
            print("\nCreating ZIP file...")
            zip_path = output_dir / f"{input_file.stem}_batches.zip"
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for batch_file in batch_files:
                    zipf.write(batch_file, batch_file.name)
            print(f"✓ ZIP file created: {zip_path}")
        
        return {
            "success": True,
            "total_rows": total_rows,
            "total_batches": len(batch_files),
            "batch_files": batch_files,
            "zip_file": zip_path
        }
        
    except FileNotFoundError:
        print(f"\n✗ Error: Input file not found: {input_file}")
        return {"success": False, "error": "File not found"}
    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        return {"success": False, "error": str(e)}


def main():
    parser = argparse.ArgumentParser(
        description="Split large CSV files into smaller batches",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s data.csv --batch-size 30000 --output-dir ./batches
  %(prog)s large_file.csv -b 50000 -o ./output --no-zip
  %(prog)s data.csv  # Uses default batch size of 30000
        """
    )
    
    parser.add_argument(
        "input_file",
        type=str,
        help="Path to the input CSV file"
    )
    
    parser.add_argument(
        "-b", "--batch-size",
        type=int,
        default=30000,
        help="Number of rows per batch (default: 30000)"
    )
    
    parser.add_argument(
        "-o", "--output-dir",
        type=str,
        default="./csv_batches",
        help="Output directory for batch files (default: ./csv_batches)"
    )
    
    parser.add_argument(
        "--no-zip",
        action="store_true",
        help="Don't create a ZIP file of the batches"
    )
    
    args = parser.parse_args()
    
    # Validate arguments
    input_file = Path(args.input_file)
    if not input_file.exists():
        print(f"\n✗ Error: File not found: {input_file}")
        sys.exit(1)
    
    if not input_file.suffix.lower() == '.csv':
        print(f"\n✗ Error: Input file must be a CSV file")
        sys.exit(1)
    
    if args.batch_size < 1:
        print(f"\n✗ Error: Batch size must be at least 1")
        sys.exit(1)
    
    output_dir = Path(args.output_dir)
    
    # Print configuration
    print("\n" + "="*60)
    print("CSV Batch Splitter - CLI Tool")
    print("="*60)
    print(f"Input file:    {input_file}")
    print(f"Batch size:    {args.batch_size:,} rows")
    print(f"Output dir:    {output_dir}")
    print(f"Create ZIP:    {'Yes' if not args.no_zip else 'No'}")
    print("="*60)
    
    # Process the file
    result = split_csv_file(
        input_file=input_file,
        batch_size=args.batch_size,
        output_dir=output_dir,
        create_zip=not args.no_zip
    )
    
    # Print results
    if result["success"]:
        print("\n" + "="*60)
        print("✓ Processing Complete!")
        print("="*60)
        print(f"Total rows processed:  {result['total_rows']:,}")
        print(f"Total batches created: {result['total_batches']}")
        print(f"Output location:       {output_dir}")
        if result.get("zip_file"):
            print(f"ZIP file:              {result['zip_file']}")
        print("="*60 + "\n")
        sys.exit(0)
    else:
        print("\n✗ Processing failed")
        sys.exit(1)


if __name__ == "__main__":
    main()