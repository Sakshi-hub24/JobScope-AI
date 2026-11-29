import { Routes, Route } from "react-router-dom";
import Layout from "./components/Layout";
import Market from "./pages/Market";
import JobsReality from "./pages/JobsReality";
import Careers from "./pages/Careers";
import Roadmap from "./pages/Roadmap";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Market />} />
        <Route path="jobs-reality" element={<JobsReality />} />
        <Route path="careers" element={<Careers />} />
        <Route path="roadmap" element={<Roadmap />} />
      </Route>
    </Routes>
  );
}
