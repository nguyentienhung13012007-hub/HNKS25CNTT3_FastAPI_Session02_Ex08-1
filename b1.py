from fastapi import FastAPI, status, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import date

app = FastAPI()

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": date(2026, 7, 1),
        "shift": "MORNING"
    }
]

class CarrierCreate(BaseModel):
    code: str
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: Literal["ACTIVE", "INACTIVE", "SUSPENDED"]

class CarrierUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = Field(None, min_length=3)
    max_weight_capacity: Optional[int] = Field(None, gt=0)
    status: Optional[Literal["ACTIVE", "INACTIVE", "SUSPENDED"]] = None

class ShipmentCreate(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(..., gt=0)
    dispatch_date: date
    shift: Literal["MORNING", "AFTERNOON", "NIGHT"]


@app.post("/carriers", status_code=status.HTTP_201_CREATED)
def create_carrier(data: CarrierCreate):
    for c in carriers:
        if c["code"] == data.code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Carrier code already exists"
            )
            
    new_id = max([c["id"] for c in carriers], default=0) + 1
    new_carrier = {"id": new_id, **data.dict()}
    carriers.append(new_carrier)
    return new_carrier

@app.get("/carriers")
def get_carriers(
    keyword: Optional[str] = None,
    status: Optional[Literal["ACTIVE", "INACTIVE", "SUSPENDED"]] = None,
    min_weight: Optional[int] = None
):
    result = carriers.copy()
    
    if keyword:
        kw = keyword.lower()
        result = [c for c in result if kw in c["code"].lower() or kw in c["name"].lower()]
        
    if status:
        result = [c for c in result if c["status"] == status]
        
    if min_weight is not None:
        result = [c for c in result if c["max_weight_capacity"] >= min_weight]
        
    return result

@app.get("/carriers/{carrier_id}")
def get_carrier_detail(carrier_id: int):
    carrier = next((c for c in carriers if c["id"] == carrier_id), None)
    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Carrier not found"
        )
    return carrier

@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, data: CarrierUpdate):
    carrier = next((c for c in carriers if c["id"] == carrier_id), None)
    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Carrier not found"
        )
        
    if data.code:
        for c in carriers:
            if c["code"] == data.code and c["id"] != carrier_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Carrier code already exists"
                )
                
    update_dict = data.dict(exclude_unset=True)
    carrier.update(update_dict)
    return carrier

@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    carrier = next((c for c in carriers if c["id"] == carrier_id), None)
    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Carrier not found"
        )
    carriers.remove(carrier)
    return {"message": "Carrier deleted successfully"}


@app.get("/shipments")
def get_shipments():
    return shipments

@app.post("/shipments", status_code=status.HTTP_201_CREATED)
def create_shipment(data: ShipmentCreate):
    carrier = next((c for c in carriers if c["id"] == data.carrier_id), None)
    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier not found"
        )
        
    if carrier["status"] != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Carrier is not active"
        )
        
    if data.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Weight exceeds maximum capacity of carrier ({carrier['max_weight_capacity']})"
        )
        
    for s in shipments:
        if (
            s["carrier_id"] == data.carrier_id and 
            s["dispatch_date"] == data.dispatch_date and 
            s["shift"] == data.shift
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Carrier already has a shipment scheduled for this date and shift"
            )
            
    new_id = max([s["id"] for s in shipments], default=0) + 1
    new_shipment = {"id": new_id, **data.dict()}
    shipments.append(new_shipment)
    return new_shipment