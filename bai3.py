# | STT | Hành vi lỗi trong code hiện tại                            | Hậu quả đối với Database MySQL                                                                                                                                                 | Cách khắc phục bằng SQLAlchemy                                                                     |
# | --- | ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------- |
# | 1   | Thiếu lệnh `db.commit()` sau `db.add(new_product)`         | Dữ liệu chỉ tồn tại trong Session của SQLAlchemy, transaction chưa được xác nhận nên MySQL không ghi dữ liệu xuống bảng `products`. API trả về thành công nhưng bảng vẫn rỗng. | Gọi `db.commit()` để xác nhận transaction và ghi dữ liệu vĩnh viễn vào database.                   |
# | 2   | Không giải phóng hoặc đóng `Session` sau khi xử lý request | Connection tới MySQL bị giữ lại trong connection pool. Khi số lượng request tăng lên có thể dẫn tới cạn kiệt kết nối (`Too many connections`).                                 | Sử dụng `try/finally` hoặc Dependency Injection với `yield` để đảm bảo `db.close()` luôn được gọi. |
# | 3   | API trả về mặc định `200 OK` thay vì `201 Created`         | Không đúng chuẩn RESTful API đối với thao tác tạo mới tài nguyên.                                                                                                              | Sử dụng `status_code=status.HTTP_201_CREATED` trong decorator của API.                             |
# | 4   | Không gọi `db.refresh(new_product)` sau khi commit         | Response không lấy được các giá trị được database sinh tự động như `id`.                                                                                                       | Gọi `db.refresh(new_product)` sau `db.commit()`.                                                   |

# code đã sửa
from fastapi import FastAPI, status
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = "mysql+pymysql://root:password@localhost:3306/ecommerce_db"

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


class ProductModel(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    price = Column(Float, nullable=False)


class ProductCreate(BaseModel):
    sku: str
    name: str
    price: float


app = FastAPI()


@app.post(
    "/products",
    status_code=status.HTTP_201_CREATED
)
def create_product(product: ProductCreate):
    db = SessionLocal()

    try:
        new_product = ProductModel(
            sku=product.sku,
            name=product.name,
            price=product.price
        )

        db.add(new_product)
        db.commit()
        db.refresh(new_product)

        return {
            "message": "Product created successfully",
            "data": {
                "id": new_product.id,
                "sku": new_product.sku,
                "name": new_product.name,
                "price": new_product.price
            }
        }

    finally:
        db.close()