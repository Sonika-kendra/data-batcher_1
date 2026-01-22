#!/bin/bash

# CSV Batch Splitter - Quick Reference Guide
# This script demonstrates common usage patterns of the CSV splitter CLI tool

echo "=========================================="
echo "CSV Batch Splitter - Quick Reference"
echo "=========================================="
echo ""

# 1. Basic usage with default settings (30,000 rows per batch)
echo "1. Basic Usage (default 30,000 rows per batch):"
echo "   python /app/scripts/csv_splitter_cli.py input.csv"
echo ""

# 2. Custom batch size
echo "2. Custom Batch Size:"
echo "   python /app/scripts/csv_splitter_cli.py input.csv --batch-size 50000"
echo "   python /app/scripts/csv_splitter_cli.py input.csv -b 100000"
echo ""

# 3. Specify output directory
echo "3. Custom Output Directory:"
echo "   python /app/scripts/csv_splitter_cli.py input.csv --output-dir ./my_batches"
echo "   python /app/scripts/csv_splitter_cli.py input.csv -o /tmp/output"
echo ""

# 4. Skip ZIP creation
echo "4. Skip ZIP File Creation:"
echo "   python /app/scripts/csv_splitter_cli.py input.csv --no-zip"
echo ""

# 5. Combine options
echo "5. Combine Multiple Options:"
echo "   python /app/scripts/csv_splitter_cli.py data.csv -b 25000 -o ./batches"
echo "   python /app/scripts/csv_splitter_cli.py large.csv -b 100000 -o /tmp/out --no-zip"
echo ""

# 6. Process multiple files
echo "6. Process Multiple Files:"
echo "   for file in *.csv; do"
echo "       python /app/scripts/csv_splitter_cli.py \"\$file\" -b 30000"
echo "   done"
echo ""

# 7. Help
echo "7. Get Help:"
echo "   python /app/scripts/csv_splitter_cli.py --help"
echo ""

echo "=========================================="
echo "Common Use Cases"
echo "=========================================="
echo ""

echo "• Split 1GB file into 50k row batches:"
echo "  python /app/scripts/csv_splitter_cli.py large_file.csv -b 50000 -o ./output"
echo ""

echo "• Quick test with small batches:"
echo "  python /app/scripts/csv_splitter_cli.py test.csv -b 100"
echo ""

echo "• Batch processing for ML training:"
echo "  python /app/scripts/csv_splitter_cli.py training_data.csv -b 10000 -o ./train_batches"
echo ""

echo "• Data migration in chunks:"
echo "  python /app/scripts/csv_splitter_cli.py export.csv -b 5000 -o ./migration"
echo ""

echo "=========================================="
echo "Output Files"
echo "=========================================="
echo ""
echo "After processing, you'll find:"
echo "  • batch_1.csv, batch_2.csv, batch_3.csv, etc."
echo "  • {filename}_batches.zip (contains all batches)"
echo "  • Each batch preserves the original CSV headers"
echo ""

echo "=========================================="
echo "Notes"
echo "=========================================="
echo ""
echo "✓ Headers are automatically preserved in every batch"
echo "✓ Batch files are numbered sequentially"
echo "✓ Progress is shown in real-time"
echo "✓ ZIP file is created by default (use --no-zip to skip)"
echo "✓ Works with CSV files of any size"
echo ""
