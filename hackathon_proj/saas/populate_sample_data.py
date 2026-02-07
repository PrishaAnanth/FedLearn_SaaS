"""
Populate Sample Client Data for Training Simulation

Adds sample federated learning client data (hospitals/clinics) to the data manager.
Run this once to set up the platform with demo data.
"""

import sys
import os
import numpy as np

# Add parent directory to path
sys.path.append(os.path.dirname(__file__))

from client_data_handler import ClientDataManager

def populate_sample_data():
    """Populate data manager with sample client datasets"""
    
    print("=" * 70)
    print("POPULATING SAMPLE CLIENT DATA")
    print("=" * 70)
    
    data_manager = ClientDataManager()
    
    # Sample client configurations (hospital/clinic data)
    clients = [
        {"id": "hospital_a", "name": "City General Hospital", "samples": 120},
        {"id": "hospital_b", "name": "Regional Medical Center", "samples": 95},
        {"id": "hospital_c", "name": "University Hospital", "samples": 150},
        {"id": "hospital_d", "name": "Community Health Center", "samples": 85},
        {"id": "hospital_e", "name": "Memorial Hospital", "samples": 110},
        {"id": "clinic_1", "name": "Downtown Clinic", "samples": 65},
        {"id": "clinic_2", "name": "Suburban Medical Clinic", "samples": 75},
    ]
    
    print(f"\n[1/2] Generating synthetic medical data for {len(clients)} clients...\n")
    
    np.random.seed(42)  # For reproducibility
    
    for i, client in enumerate(clients):
        client_id = client["id"]
        num_samples = client["samples"]
        
        # Generate synthetic features (e.g., patient vitals, lab results)
        # Features could represent: age, blood pressure, cholesterol, glucose, BMI, etc.
        features = np.random.randn(num_samples, 10)
        
        # Add some realistic variations per hospital
        # Different hospitals might have different patient demographics
        features += np.random.randn(10) * 0.5  # Hospital-specific bias
        
        # Generate labels (e.g., risk scores, treatment outcomes)
        # Using a simple linear relationship with some noise
        true_weights = np.random.randn(10) * 0.5
        labels = features @ true_weights + np.random.randn(num_samples) * 0.2
        
        # Ingest into data manager
        result = data_manager.ingest_client_data(
            client_id=client_id,
            features=features,
            labels=labels,
            metadata={
                "name": client["name"],
                "type": "healthcare_provider",
                "region": "region_" + str(i % 3 + 1)
            }
        )
        
        print(f"  ✓ {client['name']:<30} ({client_id}): {num_samples:>3} samples")
    
    print(f"\n[2/2] Computing aggregated statistics...\n")
    
    stats = data_manager.get_aggregated_stats()
    
    print(f"  Total Samples: {stats['total_samples']}")
    print(f"  Average per Client: {stats['avg_samples_per_client']:.1f}")
    print(f"  Feature Dimensions: 10")
    print(f"  Total Clients: {stats['total_clients']}")
    
    print("\n" + "=" * 70)
    print("✓ Sample data population complete!")
    print("=" * 70)
    print("\nYou can now:")
    print("  1. Start the server: python run_platform.py")
    print("  2. Navigate to: http://localhost:8001/training")
    print("  3. Run a federated training simulation")
    print("=" * 70 + "\n")
    
    return data_manager


if __name__ == "__main__":
    populate_sample_data()
