# CSV Batch Splitter Tool

A comprehensive tool to split large CSV files into smaller batches with customizable batch sizes. Includes both a web-based UI and command-line interface.

## Features

✨ **Dual Interface**: Web UI and CLI for maximum flexibility  
📦 **Batch Processing**: Split files into batches of any size (default: 30,000 rows)  
📂 **ZIP Export**: Automatically packages all batches into a single ZIP file  
🔄 **Real-time Progress**: Live progress tracking in the web interface  
📋 **Header Preservation**: Original CSV headers preserved in every batch file  
🏷️ **Smart Naming**: Batches numbered sequentially (batch_1.csv, batch_2.csv, etc.)  
🚀 **Large File Support**: Efficiently handles CSV files of any size  

---

## Web Interface

### Quick Start

1. **Access the web application**: Open your browser to the frontend URL
2. **Set batch size**: Enter your desired rows per batch (default: 30,000)
3. **Upload CSV**: Drag & drop or click to select your CSV file
4. **Process**: Click "Split CSV" to start processing
5. **Download**: Get your ZIP file when processing completes

### Features

- **Drag & Drop Upload**: Intuitive file upload with visual feedback
- **Custom Batch Size**: Configure rows per batch from 1 to 1,000,000
- **Progress Tracking**: Real-time progress bar and status updates
- **Batch Preview**: See total number of batches before download
- **ZIP Download**: Single click to download all batches

### API Endpoints

- `POST /api/upload-csv?batch_size={size}` - Upload and process CSV
- `GET /api/job-status/{job_id}` - Check processing status
- `GET /api/download-batches/{job_id}` - Download ZIP file

---

## Command-Line Interface

### Installation

The CLI tool is located at `/app/scripts/csv_splitter_cli.py` and is ready to use.

### Usage

```bash
# Basic usage (default 30,000 rows per batch)
python /app/scripts/csv_splitter_cli.py input.csv

# Custom batch size
python /app/scripts/csv_splitter_cli.py input.csv --batch-size 50000

# Specify output directory
python /app/scripts/csv_splitter_cli.py input.csv -b 25000 -o ./my_batches

# Skip ZIP creation (only create individual CSV files)
python /app/scripts/csv_splitter_cli.py input.csv --no-zip
```

### CLI Options

| Option | Short | Description | Default |
|--------|-------|-------------|---------|
| `--batch-size` | `-b` | Number of rows per batch | 30000 |
| `--output-dir` | `-o` | Output directory for batch files | ./csv_batches |
| `--no-zip` | - | Skip ZIP file creation | false |
| `--help` | `-h` | Show help message | - |

### Examples

```bash
# Split a large dataset into 100k row batches
python /app/scripts/csv_splitter_cli.py large_dataset.csv -b 100000 -o ./output

# Process multiple files
for file in *.csv; do
    python /app/scripts/csv_splitter_cli.py "$file" -b 30000
done

# Quick test with small batch size
python /app/scripts/csv_splitter_cli.py test.csv --batch-size 1000 --output-dir ./test_output
```

---

## Technical Details

### Backend (FastAPI)

**Technology Stack:**
- FastAPI for REST API
- Motor (AsyncIO MongoDB driver)
- CSV processing with Python's native csv module
- Background task processing
- ZIP file creation with zipfile module

**Processing Logic:**
1. File uploaded and stored in `/tmp/csv_uploads/`
2. Background task splits CSV into batches
3. Each batch saved in `/tmp/csv_batches/{job_id}/`
4. All batches packaged into ZIP file
5. Status tracked in memory (job_status dict)

### Frontend (React)

**Technology Stack:**
- React 19
- Shadcn/UI components (Card, Button, Input, Progress)
- Axios for API calls
- Sonner for toast notifications
- Lucide React for icons

**User Experience:**
- Drag & drop file upload
- Real-time progress polling (1-second intervals)
- Automatic cleanup on reset
- Responsive design with Tailwind CSS

### File Structure

```
/app/
├── backend/
│   └── server.py              # FastAPI server with CSV processing
├── frontend/
│   └── src/
│       ├── App.js             # Main React app
│       ├── App.css            # Global styles
│       └── components/
│           └── CSVBatchSplitter.jsx  # Main UI component
├── scripts/
│   └── csv_splitter_cli.py    # Command-line tool
└── CSV_BATCH_SPLITTER_README.md  # This file
```

---

## Performance Considerations

### Large Files

- **Streaming**: Files processed in chunks to handle large datasets
- **Memory Efficient**: Only one batch held in memory at a time
- **Background Processing**: Long-running tasks don't block the API
- **Progress Tracking**: Real-time feedback for long operations

### Recommendations

| File Size | Recommended Batch Size | Processing Time (est.) |
|-----------|------------------------|------------------------|
| < 100 MB | 30,000 rows | < 10 seconds |
| 100 MB - 1 GB | 50,000 rows | 10-60 seconds |
| 1 GB - 5 GB | 100,000 rows | 1-5 minutes |
| > 5 GB | 200,000+ rows | 5+ minutes |

---

## Use Cases

### Data Processing
- Split large datasets for parallel processing
- Prepare data for ETL pipelines
- Batch import to databases with row limits

### Machine Learning
- Create training/validation/test splits
- Batch processing for model training
- Dataset distribution across nodes

### Data Migration
- Split files for cloud uploads with size limits
- Batch imports to avoid timeouts
- Incremental data transfers

### Reporting
- Generate periodic batch reports
- Split data by time periods
- Create manageable file sizes for sharing

---

## Error Handling

### Web Interface
- File validation (CSV only)
- Batch size validation (1 to 1,000,000)
- Connection error handling
- Progress polling with automatic cleanup

### CLI
- File existence checks
- Format validation
- Input validation with helpful error messages
- Graceful error recovery

---

## Development

### Running the Application

**Backend:**
```bash
# Backend runs on port 8001 (managed by supervisor)
sudo supervisorctl restart backend
```

**Frontend:**
```bash
# Frontend runs on port 3000 (managed by supervisor)
sudo supervisorctl restart frontend
```

### Testing

**Web Interface:**
1. Upload a test CSV file
2. Set batch size to 3 (for quick testing)
3. Verify progress updates
4. Download and extract ZIP
5. Check batch files have correct headers and row counts

**CLI:**
```bash
# Create test CSV
cat > test.csv << 'EOF'
Name,Email,Age
John,john@email.com,30
Jane,jane@email.com,25
Bob,bob@email.com,35
EOF

# Run CLI
python /app/scripts/csv_splitter_cli.py test.csv -b 1 -o ./test_output

# Verify output
ls -lh ./test_output/
cat ./test_output/batch_1.csv
```

---

## Troubleshooting

### Common Issues

**Upload fails:**
- Check file is valid CSV format
- Verify file size is reasonable
- Check backend logs: `tail -n 100 /var/log/supervisor/backend.*.log`

**Progress stuck:**
- Check browser console for errors
- Verify backend is running: `sudo supervisorctl status backend`
- Check job status via API: `curl {BACKEND_URL}/api/job-status/{job_id}`

**CLI errors:**
- Verify file path is correct
- Check file permissions
- Ensure output directory is writable

### Logs

**Backend logs:**
```bash
tail -f /var/log/supervisor/backend.*.log
```

**Frontend logs:**
Check browser console (F12)

---

## Future Enhancements

- [ ] Support for different delimiters (TSV, pipe-separated)
- [ ] Column selection (split only specific columns)
- [ ] Data filtering before splitting
- [ ] Persistent job history in MongoDB
- [ ] File cleanup scheduler
- [ ] Resume interrupted splits
- [ ] Preview first few rows before processing
- [ ] Multiple file upload
- [ ] Compression level options
- [ ] Excel file support
- [ ] Direct cloud storage upload (S3, GCS)

---

## License

MIT License - feel free to use and modify as needed.

---

## Support

For issues, questions, or suggestions, please create an issue in the repository.

**Made with ❤️ using FastAPI + React + MongoDB**
