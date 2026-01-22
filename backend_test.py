#!/usr/bin/env python3
"""
Backend API Testing for CSV Batch Splitter
Tests all API endpoints and CSV processing functionality
"""

import requests
import sys
import time
import csv
import io
from pathlib import Path
import tempfile
import zipfile

class CSVBatchSplitterTester:
    def __init__(self, base_url="https://data-batcher.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.job_id = None

    def log_test(self, name, success, message=""):
        """Log test results"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name}: PASSED {message}")
        else:
            print(f"❌ {name}: FAILED {message}")
        return success

    def create_test_csv(self, rows=100):
        """Create a test CSV file with specified number of rows"""
        csv_content = "Name,Email,Age,City\n"
        for i in range(rows):
            csv_content += f"User{i+1},user{i+1}@example.com,{25+i%40},City{i%10}\n"
        return csv_content

    def test_api_root(self):
        """Test the API root endpoint"""
        try:
            response = requests.get(f"{self.api_url}/", timeout=10)
            success = response.status_code == 200 and "CSV Batch Splitter API" in response.text
            return self.log_test("API Root", success, f"Status: {response.status_code}")
        except Exception as e:
            return self.log_test("API Root", False, f"Error: {str(e)}")

    def test_upload_csv(self, batch_size=30):
        """Test CSV upload endpoint"""
        try:
            # Create test CSV
            csv_content = self.create_test_csv(100)  # 100 rows for testing
            
            # Prepare file upload
            files = {
                'file': ('test.csv', io.StringIO(csv_content), 'text/csv')
            }
            
            response = requests.post(
                f"{self.api_url}/upload-csv?batch_size={batch_size}",
                files=files,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                if 'job_id' in data:
                    self.job_id = data['job_id']
                    return self.log_test("CSV Upload", True, f"Job ID: {self.job_id}")
                else:
                    return self.log_test("CSV Upload", False, "No job_id in response")
            else:
                return self.log_test("CSV Upload", False, f"Status: {response.status_code}, Response: {response.text}")
                
        except Exception as e:
            return self.log_test("CSV Upload", False, f"Error: {str(e)}")

    def test_job_status(self):
        """Test job status endpoint"""
        if not self.job_id:
            return self.log_test("Job Status", False, "No job_id available")
        
        try:
            response = requests.get(f"{self.api_url}/job-status/{self.job_id}", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ['job_id', 'status', 'progress']
                has_all_fields = all(field in data for field in required_fields)
                return self.log_test("Job Status", has_all_fields, f"Status: {data.get('status')}, Progress: {data.get('progress')}%")
            else:
                return self.log_test("Job Status", False, f"Status: {response.status_code}")
                
        except Exception as e:
            return self.log_test("Job Status", False, f"Error: {str(e)}")

    def test_job_completion(self, timeout=60):
        """Wait for job completion and test status updates"""
        if not self.job_id:
            return self.log_test("Job Completion", False, "No job_id available")
        
        start_time = time.time()
        last_progress = -1
        
        try:
            while time.time() - start_time < timeout:
                response = requests.get(f"{self.api_url}/job-status/{self.job_id}", timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    status = data.get('status')
                    progress = data.get('progress', 0)
                    
                    # Log progress updates
                    if progress != last_progress:
                        print(f"   Progress: {progress}% - {data.get('message', '')}")
                        last_progress = progress
                    
                    if status == "completed":
                        return self.log_test("Job Completion", True, f"Completed in {time.time() - start_time:.1f}s")
                    elif status == "failed":
                        return self.log_test("Job Completion", False, f"Job failed: {data.get('message')}")
                    
                    time.sleep(2)  # Poll every 2 seconds
                else:
                    return self.log_test("Job Completion", False, f"Status check failed: {response.status_code}")
            
            return self.log_test("Job Completion", False, "Timeout waiting for completion")
            
        except Exception as e:
            return self.log_test("Job Completion", False, f"Error: {str(e)}")

    def test_download_batches(self):
        """Test batch download endpoint"""
        if not self.job_id:
            return self.log_test("Download Batches", False, "No job_id available")
        
        try:
            response = requests.get(f"{self.api_url}/download-batches/{self.job_id}", timeout=30)
            
            if response.status_code == 200:
                # Check if it's a ZIP file
                if response.headers.get('content-type') == 'application/zip':
                    # Verify ZIP content
                    with tempfile.NamedTemporaryFile() as temp_file:
                        temp_file.write(response.content)
                        temp_file.flush()
                        
                        try:
                            with zipfile.ZipFile(temp_file.name, 'r') as zip_ref:
                                files = zip_ref.namelist()
                                csv_files = [f for f in files if f.endswith('.csv')]
                                return self.log_test("Download Batches", len(csv_files) > 0, f"ZIP contains {len(csv_files)} CSV files")
                        except zipfile.BadZipFile:
                            return self.log_test("Download Batches", False, "Invalid ZIP file")
                else:
                    return self.log_test("Download Batches", False, f"Wrong content type: {response.headers.get('content-type')}")
            else:
                return self.log_test("Download Batches", False, f"Status: {response.status_code}")
                
        except Exception as e:
            return self.log_test("Download Batches", False, f"Error: {str(e)}")

    def test_csv_splitting_logic(self):
        """Test CSV splitting with specific batch size and verify results"""
        try:
            # Create test CSV with known data
            test_rows = 25  # Small number for easy verification
            batch_size = 10  # Should create 3 batches (10, 10, 5)
            csv_content = self.create_test_csv(test_rows)
            
            # Upload and process
            files = {
                'file': ('test_split.csv', io.StringIO(csv_content), 'text/csv')
            }
            
            response = requests.post(
                f"{self.api_url}/upload-csv?batch_size={batch_size}",
                files=files,
                timeout=30
            )
            
            if response.status_code != 200:
                return self.log_test("CSV Splitting Logic", False, f"Upload failed: {response.status_code}")
            
            job_id = response.json().get('job_id')
            if not job_id:
                return self.log_test("CSV Splitting Logic", False, "No job_id received")
            
            # Wait for completion
            start_time = time.time()
            while time.time() - start_time < 30:
                status_response = requests.get(f"{self.api_url}/job-status/{job_id}", timeout=10)
                if status_response.status_code == 200:
                    status_data = status_response.json()
                    if status_data.get('status') == 'completed':
                        expected_batches = (test_rows + batch_size - 1) // batch_size  # Ceiling division
                        actual_batches = status_data.get('total_batches', 0)
                        
                        if actual_batches == expected_batches:
                            return self.log_test("CSV Splitting Logic", True, f"Correct batch count: {actual_batches}")
                        else:
                            return self.log_test("CSV Splitting Logic", False, f"Expected {expected_batches} batches, got {actual_batches}")
                    elif status_data.get('status') == 'failed':
                        return self.log_test("CSV Splitting Logic", False, f"Processing failed: {status_data.get('message')}")
                
                time.sleep(1)
            
            return self.log_test("CSV Splitting Logic", False, "Timeout waiting for processing")
            
        except Exception as e:
            return self.log_test("CSV Splitting Logic", False, f"Error: {str(e)}")

    def test_error_handling(self):
        """Test error handling for invalid requests"""
        try:
            # Test invalid job ID
            response = requests.get(f"{self.api_url}/job-status/invalid-job-id", timeout=10)
            invalid_job_handled = response.status_code == 404
            
            # Test non-CSV file upload
            files = {
                'file': ('test.txt', io.StringIO('This is not a CSV'), 'text/plain')
            }
            response = requests.post(f"{self.api_url}/upload-csv", files=files, timeout=10)
            non_csv_handled = response.status_code == 400
            
            success = invalid_job_handled and non_csv_handled
            return self.log_test("Error Handling", success, f"Invalid job: {invalid_job_handled}, Non-CSV: {non_csv_handled}")
            
        except Exception as e:
            return self.log_test("Error Handling", False, f"Error: {str(e)}")

    def run_all_tests(self):
        """Run all backend tests"""
        print("="*60)
        print("CSV Batch Splitter - Backend API Tests")
        print("="*60)
        print(f"Testing API at: {self.api_url}")
        print()
        
        # Run tests in sequence
        self.test_api_root()
        self.test_upload_csv()
        self.test_job_status()
        self.test_job_completion()
        self.test_download_batches()
        self.test_csv_splitting_logic()
        self.test_error_handling()
        
        # Print summary
        print()
        print("="*60)
        print(f"Test Results: {self.tests_passed}/{self.tests_run} passed")
        print("="*60)
        
        return self.tests_passed == self.tests_run

def main():
    tester = CSVBatchSplitterTester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())