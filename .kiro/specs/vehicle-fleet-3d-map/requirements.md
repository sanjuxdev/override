# Vehicle Fleet 3D + Logistics Control Map — Requirements

## Overview

**Feature Name:** `vehicle-fleet-3d-map`

**Summary:** A comprehensive vehicle fleet visualization system featuring ~45 realistic procedural 3D vehicle models across four transport modes (road, rail, air, water), a full slot addressing system for container highlighting, a vehicle fleet catalog page, and upgraded logistics control map with OpenFreeMap vector tiles and OSRM routing integration.

**Business Value:** Enables operations managers to visualize the complete vehicle fleet, understand slot allocation for containerized cargo, and investigate logistics disruptions through an integrated map interface that connects to the existing OVERRIDE task investigation workflow.

---

## Requirements

### Requirement 1: 3D Vehicle Model Library

**User Story:** As an operations manager, I want to see realistic 3D visualizations of all vehicle types in our fleet, so that I can quickly identify and understand the capabilities of different transport assets.

#### Acceptance Criteria

1. WHEN the system renders a road vehicle THEN the system SHALL display a procedurally-generated 3D model with accurate real-world proportions for that vehicle type
2. WHEN the system renders a rail vehicle THEN the system SHALL display a procedurally-generated 3D model with accurate real-world proportions for that locomotive or wagon type
3. WHEN the system renders an air vehicle THEN the system SHALL display a procedurally-generated 3D model with accurate real-world proportions for that aircraft or drone type
4. WHEN the system renders a water vessel THEN the system SHALL display a procedurally-generated 3D model with accurate real-world proportions for that vessel type
5. WHEN the system renders a cargo container or ULD THEN the system SHALL display a procedurally-generated 3D model with accurate real-world proportions
6. WHEN a 3D vehicle model is rendered THEN the system SHALL use PBR (Physically Based Rendering) materials with appropriate roughness and metalness values
7. WHEN a 3D vehicle model requires textures THEN the system SHALL generate textures procedurally using canvas API
