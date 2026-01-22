import { useState, useRef } from "react";
import axios from "axios";
import { Upload, Download, FileSpreadsheet, Check, Loader2, Settings2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { toast } from "sonner";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function CSVBatchSplitter() {
  const [file, setFile] = useState(null);
  const [batchSize, setBatchSize] = useState(30000);
  const [jobId, setJobId] = useState(null);
  const [jobStatus, setJobStatus] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef(null);
  const pollIntervalRef = useRef(null);

  const handleFileSelect = (selectedFile) => {
    if (selectedFile && selectedFile.name.endsWith('.csv')) {
      setFile(selectedFile);
      setJobId(null);
      setJobStatus(null);
      toast.success(`Selected: ${selectedFile.name}`);
    } else {
      toast.error("Please select a valid CSV file");
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const droppedFile = e.dataTransfer.files[0];
    handleFileSelect(droppedFile);
  };

  const pollJobStatus = async (id) => {
    try {
      const response = await axios.get(`${API}/job-status/${id}`);
      setJobStatus(response.data);

      if (response.data.status === "completed" || response.data.status === "failed") {
        clearInterval(pollIntervalRef.current);
        if (response.data.status === "completed") {
          toast.success("CSV splitting completed!");
        } else {
          toast.error(response.data.message || "Processing failed");
        }
      }
    } catch (error) {
      console.error("Error polling job status:", error);
      clearInterval(pollIntervalRef.current);
    }
  };

  const handleUpload = async () => {
    if (!file) {
      toast.error("Please select a CSV file first");
      return;
    }

    if (batchSize < 1 || batchSize > 1000000) {
      toast.error("Batch size must be between 1 and 1,000,000");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    try {
      toast.loading("Uploading CSV file...");
      const response = await axios.post(`${API}/upload-csv?batch_size=${batchSize}`, formData, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      });

      const newJobId = response.data.job_id;
      setJobId(newJobId);
      toast.dismiss();
      toast.success("Upload successful! Processing started...");

      // Start polling for job status
      pollIntervalRef.current = setInterval(() => pollJobStatus(newJobId), 1000);
    } catch (error) {
      toast.dismiss();
      toast.error(error.response?.data?.detail || "Upload failed");
      console.error("Upload error:", error);
    }
  };

  const handleDownload = async () => {
    if (!jobId) return;

    try {
      toast.loading("Preparing download...");
      const response = await axios.get(`${API}/download-batches/${jobId}`, {
        responseType: "blob",
      });

      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `csv_batches_${jobId}.zip`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      toast.dismiss();
      toast.success("Download started!");
    } catch (error) {
      toast.dismiss();
      toast.error("Download failed");
      console.error("Download error:", error);
    }
  };

  const handleReset = () => {
    setFile(null);
    setJobId(null);
    setJobStatus(null);
    setBatchSize(30000);
    if (pollIntervalRef.current) {
      clearInterval(pollIntervalRef.current);
    }
  };

  return (
    <div className="min-h-screen p-6 flex items-center justify-center">
      <div className="w-full max-w-4xl">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="flex items-center justify-center gap-3 mb-3">
            <FileSpreadsheet className="w-12 h-12 text-blue-600" />
            <h1 className="text-4xl sm:text-5xl font-bold text-gray-900" style={{ fontFamily: 'Manrope, sans-serif' }}>
              CSV Batch Splitter
            </h1>
          </div>
          <p className="text-base text-gray-600 max-w-2xl mx-auto">
            Split large CSV files into smaller batches with custom sizes. Perfect for processing big datasets efficiently.
          </p>
        </div>

        {/* Main Card */}
        <Card className="shadow-xl border-gray-200" data-testid="main-card">
          <CardHeader className="bg-gradient-to-r from-blue-50 to-indigo-50 border-b">
            <CardTitle className="text-2xl" style={{ fontFamily: 'Manrope, sans-serif' }}>Upload & Configure</CardTitle>
            <CardDescription>Upload your CSV file and set your preferred batch size</CardDescription>
          </CardHeader>
          <CardContent className="p-6 space-y-6">
            {/* Batch Size Configuration */}
            <div className="space-y-2">
              <Label htmlFor="batch-size" className="text-base font-semibold flex items-center gap-2">
                <Settings2 className="w-4 h-4" />
                Batch Size
              </Label>
              <Input
                id="batch-size"
                type="number"
                min="1"
                max="1000000"
                value={batchSize}
                onChange={(e) => setBatchSize(parseInt(e.target.value) || 30000)}
                className="text-lg h-12"
                placeholder="Enter batch size"
                data-testid="batch-size-input"
              />
              <p className="text-sm text-gray-500">Number of rows per batch file (default: 30,000)</p>
            </div>

            {/* File Upload Area */}
            <div
              className={`border-2 border-dashed rounded-xl p-8 transition-all duration-200 ${
                isDragging
                  ? "border-blue-500 bg-blue-50 scale-[1.02]"
                  : "border-gray-300 hover:border-blue-400 hover:bg-blue-50/30"
              }`}
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
              data-testid="upload-area"
            >
              <input
                ref={fileInputRef}
                type="file"
                accept=".csv"
                className="hidden"
                onChange={(e) => handleFileSelect(e.target.files[0])}
                data-testid="file-input"
              />
              <div className="flex flex-col items-center gap-3 cursor-pointer">
                <div className="p-4 bg-blue-100 rounded-full">
                  <Upload className="w-8 h-8 text-blue-600" />
                </div>
                {file ? (
                  <div className="text-center">
                    <p className="text-lg font-semibold text-gray-900" data-testid="selected-file-name">{file.name}</p>
                    <p className="text-sm text-gray-500">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
                  </div>
                ) : (
                  <div className="text-center">
                    <p className="text-lg font-semibold text-gray-700">Drop your CSV file here</p>
                    <p className="text-sm text-gray-500">or click to browse</p>
                  </div>
                )}
              </div>
            </div>

            {/* Action Buttons */}
            <div className="flex gap-3">
              <Button
                onClick={handleUpload}
                disabled={!file || (jobStatus && jobStatus.status === "processing")}
                className="flex-1 h-12 text-base font-semibold bg-blue-600 hover:bg-blue-700 transition-colors"
                data-testid="upload-button"
              >
                {jobStatus && jobStatus.status === "processing" ? (
                  <>
                    <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                    Processing...
                  </>
                ) : (
                  <>
                    <Upload className="w-5 h-5 mr-2" />
                    Split CSV
                  </>
                )}
              </Button>
              <Button
                onClick={handleReset}
                variant="outline"
                className="h-12 px-6 text-base font-semibold border-2 hover:bg-gray-50 transition-colors"
                data-testid="reset-button"
              >
                Reset
              </Button>
            </div>

            {/* Progress Section */}
            {jobStatus && (
              <div className="space-y-4 p-6 bg-gradient-to-br from-blue-50 to-indigo-50 rounded-xl border border-blue-200" data-testid="progress-section">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-lg font-bold text-gray-900" style={{ fontFamily: 'Manrope, sans-serif' }}>
                      Processing Status
                    </h3>
                    <p className="text-sm text-gray-600 mt-1" data-testid="status-message">{jobStatus.message}</p>
                  </div>
                  {jobStatus.status === "completed" && (
                    <div className="p-2 bg-green-100 rounded-full">
                      <Check className="w-6 h-6 text-green-600" />
                    </div>
                  )}
                </div>

                {/* Progress Bar */}
                <div className="space-y-2">
                  <div className="flex justify-between text-sm font-medium">
                    <span data-testid="progress-text">Progress: {jobStatus.progress}%</span>
                    {jobStatus.total_batches && (
                      <span data-testid="batch-count">Total Batches: {jobStatus.total_batches}</span>
                    )}
                  </div>
                  <Progress value={jobStatus.progress} className="h-3" data-testid="progress-bar" />
                </div>

                {/* Download Button */}
                {jobStatus.zip_ready && (
                  <Button
                    onClick={handleDownload}
                    className="w-full h-12 text-base font-semibold bg-green-600 hover:bg-green-700 transition-colors"
                    data-testid="download-button"
                  >
                    <Download className="w-5 h-5 mr-2" />
                    Download ZIP ({jobStatus.total_batches} batches)
                  </Button>
                )}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Instructions Card */}
        <Card className="mt-6 shadow-lg border-gray-200">
          <CardHeader className="bg-gradient-to-r from-indigo-50 to-purple-50">
            <CardTitle className="text-xl" style={{ fontFamily: 'Manrope, sans-serif' }}>How to Use</CardTitle>
          </CardHeader>
          <CardContent className="p-6">
            <ol className="space-y-3 text-gray-700">
              <li className="flex items-start gap-3">
                <span className="flex-shrink-0 w-7 h-7 bg-blue-600 text-white rounded-full flex items-center justify-center text-sm font-bold">1</span>
                <span>Set your desired batch size (default is 30,000 rows per file)</span>
              </li>
              <li className="flex items-start gap-3">
                <span className="flex-shrink-0 w-7 h-7 bg-blue-600 text-white rounded-full flex items-center justify-center text-sm font-bold">2</span>
                <span>Upload your CSV file by dragging & dropping or clicking the upload area</span>
              </li>
              <li className="flex items-start gap-3">
                <span className="flex-shrink-0 w-7 h-7 bg-blue-600 text-white rounded-full flex items-center justify-center text-sm font-bold">3</span>
                <span>Click "Split CSV" to start processing</span>
              </li>
              <li className="flex items-start gap-3">
                <span className="flex-shrink-0 w-7 h-7 bg-blue-600 text-white rounded-full flex items-center justify-center text-sm font-bold">4</span>
                <span>Monitor progress in real-time</span>
              </li>
              <li className="flex items-start gap-3">
                <span className="flex-shrink-0 w-7 h-7 bg-blue-600 text-white rounded-full flex items-center justify-center text-sm font-bold">5</span>
                <span>Download the ZIP file containing all batch files when ready</span>
              </li>
            </ol>
            <div className="mt-4 p-4 bg-blue-50 rounded-lg border border-blue-200">
              <p className="text-sm text-gray-700">
                <strong>Note:</strong> Each batch file will preserve the original CSV headers and be named sequentially (batch_1.csv, batch_2.csv, etc.)
              </p>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}