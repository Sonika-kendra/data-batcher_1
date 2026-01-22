import { useState } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import CSVBatchSplitter from "@/components/CSVBatchSplitter";

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<CSVBatchSplitter />} />
        </Routes>
      </BrowserRouter>
    </div>
  );
}

export default App;