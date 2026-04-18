from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.schemas.contracts import (
    DataContractCreate,
    DataContractUpdate,
    DataContractResponse,
    ContractValidationResponse,
)
from api.models.contract import DataContract, ContractValidation
from api.services.contract_validator import ContractValidator
from api.utils.database import get_db

router = APIRouter(prefix="/contracts", tags=["contracts"])


@router.get("", response_model=list[DataContractResponse])
async def list_contracts(
    table_name: str | None = None,
    is_active: bool | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    query = select(DataContract)
    if table_name:
        query = query.where(DataContract.table_name == table_name)
    if is_active is not None:
        query = query.where(DataContract.is_active == is_active)
    query = query.offset(skip).limit(limit).order_by(DataContract.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()


@router.post("", response_model=DataContractResponse, status_code=201)
async def create_contract(
    payload: DataContractCreate, db: AsyncSession = Depends(get_db)
):
    contract = DataContract(**payload.model_dump())
    db.add(contract)
    await db.flush()
    await db.refresh(contract)
    return contract


@router.get("/{contract_id}", response_model=DataContractResponse)
async def get_contract(contract_id: UUID, db: AsyncSession = Depends(get_db)):
    contract = await db.get(DataContract, contract_id)
    if not contract:
        raise HTTPException(404, "Contract not found")
    return contract


@router.patch("/{contract_id}", response_model=DataContractResponse)
async def update_contract(
    contract_id: UUID,
    payload: DataContractUpdate,
    db: AsyncSession = Depends(get_db),
):
    contract = await db.get(DataContract, contract_id)
    if not contract:
        raise HTTPException(404, "Contract not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(contract, field, value)
    await db.flush()
    await db.refresh(contract)
    return contract


@router.delete("/{contract_id}", status_code=204)
async def delete_contract(contract_id: UUID, db: AsyncSession = Depends(get_db)):
    contract = await db.get(DataContract, contract_id)
    if not contract:
        raise HTTPException(404, "Contract not found")
    await db.delete(contract)


@router.post(
    "/{contract_id}/validate",
    response_model=ContractValidationResponse,
)
async def validate_contract(
    contract_id: UUID,
    run_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
):
    contract = await db.get(DataContract, contract_id)
    if not contract:
        raise HTTPException(404, "Contract not found")
    validator = ContractValidator(db)
    result = await validator.validate(contract, run_id)
    await db.flush()
    await db.refresh(result)
    return result


@router.get(
    "/{contract_id}/validations",
    response_model=list[ContractValidationResponse],
)
async def list_validations(
    contract_id: UUID,
    passed: bool | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    query = select(ContractValidation).where(
        ContractValidation.contract_id == contract_id
    )
    if passed is not None:
        query = query.where(ContractValidation.passed == passed)
    query = query.offset(skip).limit(limit).order_by(
        ContractValidation.created_at.desc()
    )
    result = await db.execute(query)
    return result.scalars().all()
