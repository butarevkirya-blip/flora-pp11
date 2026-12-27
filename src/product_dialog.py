from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QComboBox, QSpinBox,
    QPushButton, QMessageBox, QHBoxLayout
)

from db import get_connection


class ProductDialog(QDialog):
    """Окно выбора размера/количества для добавления товара в корзину."""

    def __init__(self, product_id, parent=None):
        super().__init__(parent)
        self.product_id = product_id
        self.selected_variant_id = None
        self.selected_quantity = 0
        self.selected_price = 0.0
        self.selected_name = None
        self.selected_size = None

        self.setWindowTitle("Карточка товара")
        self.setFixedSize(450, 300)

        layout = QVBoxLayout()

        # Название товара
        self.title_label = QLabel()
        self.title_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(self.title_label)

        # Список вариантов
        layout.addWidget(QLabel("Выберите размер/вариант:"))
        self.variant_combo = QComboBox()
        self.variant_combo.currentIndexChanged.connect(self.on_variant_changed)
        layout.addWidget(self.variant_combo)

        # Количество
        layout.addWidget(QLabel("Количество:"))
        self.quantity_spin = QSpinBox()
        self.quantity_spin.setMinimum(1)
        layout.addWidget(self.quantity_spin)

        # Цена
        self.price_label = QLabel("Цена: —")
        layout.addWidget(self.price_label)

        # Кнопки
        btn_layout = QHBoxLayout()
        btn_add = QPushButton("Добавить в корзину")
        btn_add.clicked.connect(self.on_add_clicked)
        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_add)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

        # Загружаем данные
        self.load_product()
        self.load_variants()

    def load_product(self):
        """Загружает название товара."""
        conn = get_connection()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT name FROM products WHERE product_id = %s",
                (self.product_id,)
            )
            row = cur.fetchone()
            if row:
                self.title_label.setText(row[0])
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
        finally:
            conn.close()

    def load_variants(self):
        """Загружает варианты размеров с ценой и остатком."""
        conn = get_connection()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT pv.variant_id, pv.size_code, pv.price, si.quantity
                FROM product_variants pv
                JOIN stock_items si ON si.variant_id = pv.variant_id
                WHERE pv.product_id = %s
                ORDER BY pv.size_code
            """, (self.product_id,))
            rows = cur.fetchall()

            self.variant_combo.blockSignals(True)
            self.variant_combo.clear()
            for variant_id, size_code, price, quantity in rows:
                self.variant_combo.addItem(
                    f"{size_code} — {price:.2f} ₽ (остаток: {quantity})",
                    {
                        "variant_id": variant_id,
                        "size_code": size_code,
                        "price": float(price),
                        "quantity": quantity
                    }
                )
            self.variant_combo.blockSignals(False)

            self.on_variant_changed()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
        finally:
            conn.close()

    def on_variant_changed(self):
        """При смене варианта обновляет максимальное количество и цену."""
        data = self.variant_combo.currentData()
        if not data:
            return

        available = data["quantity"]
        if available <= 0:
            self.quantity_spin.setMaximum(0)
            self.price_label.setText("Нет в наличии")
            return

        self.quantity_spin.setMaximum(available)
        self.quantity_spin.setValue(1)
        self.price_label.setText(
            f"Цена за единицу: {data['price']:.2f} ₽ "
            f"(итого: {data['price'] * self.quantity_spin.value():.2f} ₽)"
        )

    def on_add_clicked(self):
        data = self.variant_combo.currentData()
        if not data:
            QMessageBox.warning(self, "Ошибка", "Выберите вариант")
            return

        qty = self.quantity_spin.value()
        if qty <= 0:
            QMessageBox.warning(self, "Ошибка", "Количество должно быть больше 0")
            return

        if qty > data["quantity"]:
            QMessageBox.warning(
                self, "Ошибка",
                f"На складе только {data['quantity']} шт."
            )
            return

        self.selected_variant_id = data["variant_id"]
        self.selected_size = data["size_code"]
        self.selected_price = data["price"]
        self.selected_quantity = qty
        self.accept()