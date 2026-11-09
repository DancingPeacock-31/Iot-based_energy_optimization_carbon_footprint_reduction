# EnergyFlow Frontend

The EnergyFlow frontend is a React and TypeScript dashboard for monitoring energy consumption, viewing carbon-emission estimates, exploring optimization recommendations, and accessing machine-learning insights from the FastAPI backend.

## Technology Stack

- React
- TypeScript
- Vite
- Recharts
- Lucide React
- CSS

## Features

The dashboard includes:

- Dashboard overview and energy metrics.
- Device management.
- Sensor-reading visualization.
- Energy-consumption analysis.
- Carbon-emission summaries.
- Optimization scenarios and recommendations.
- Power prediction and forecasting.
- Anomaly detection.
- Reports and data export.
- Settings and backend connectivity status.

## Requirements

- Node.js
- npm
- Running EnergyFlow FastAPI backend.
- PostgreSQL configured through the backend.

## Installation

From the project root:

```bash
cd frontend
npm install
```

## Run the Development Server

```bash
npm run dev
```

Open:

```text
http://localhost:5173
```

## Production Build

```bash
npm run build
```

Vite generates the production build in the `dist/` directory.

## Backend Connection

The frontend communicates with the FastAPI backend.

Default local backend address:

```text
http://127.0.0.1:8002
```

Start the backend separately before testing dashboard features that require API data.

## Project Structure

```text
frontend/
├── public/
├── src/
│   ├── assets/
│   ├── App.tsx
│   ├── App.css
│   ├── index.css
│   └── main.tsx
├── index.html
├── package.json
├── package-lock.json
└── vite.config.ts
```

## Data and Integration Notes

- Dashboard values depend on the backend API responses.
- Historical and synthetic data must not be presented as live ESP32 readings.
- Optimization results are estimates until validated with physical measurements.
- MQTT-based live device communication is a planned integration milestone.

## Development

To check the frontend build:

```bash
npm run build
```

To start the local development server:

```bash
npm run dev
```

---

Part of the EnergyFlow IoT-Based Energy Optimization and Carbon Footprint Reduction System.
