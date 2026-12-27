from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QMessageBox, QInputDialog, QDialog,
    QComboBox, QSpinBox, QDateEdit, QFormLayout
)
from PyQt5.QtCore import QDate, Qt

from db import get_connection


class AddOrderDialog(QDialog):
    """Диалог создания нового заказа (менеджер/админ)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Новый заказ")
        self.setFixedSize(350, 200)

        layout = QFormLayout()

        self.user_combo = QComboBox()
        layout.addRow("Клиент:", self.user_combo)

        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(QDate.currentDate())
        layout.addRow("Дата:", self.date_edit)

        btn_layout = QHBoxLayout()
        btn_ok = QPushButton("Создать")
        btn_ok.clicked.connect(self.on_ok)
        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_ok)
        btn_layout.addWidget(btn_cancel)
        layout.addRow(btn_layout)

        self.setLayout(layout)
        self.load_users()
        self.selected_user_id = None
        self.selected_date = None

    def load_users(self):
        conn = get_connection()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("SELECT user_id, full_name FROM users ORDER BY full_name")
            for user_id, full_name in cur.fetchall():
                self.user_combo.addItem(full_name, user_id)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
        finally:
            conn.close()

    def on_ok(self):
        self.selected_user_id = self.user_combo.currentData()
        self.selected_date = self.date_edit.date().toPyDate()
        self.accept()


class AddOrderItemDialog(QDialog):
    """Диалог добавления позиции в существующий заказ."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Добавить позицию в заказ")
        self.setFixedSize(450, 300)

        layout = QFormLayout()

        self.product_combo = QComboBox()
        self.product_combo.currentIndexChanged.connect(self.load_variants)
        layout.addRow("Товар:", self.product_combo)

        self.variant_combo = QComboBox()
        layout.addRow("Вариант:", self.variant_combo)

        self.quantity_spin = QSpinBox()
        self.quantity_spin.setMinimum(1)
        layout.addRow("Количество:", self.quantity_spin)

        btn_layout = QHBoxLayout()
        btn_ok = QPushButton("Добавить")
        btn_ok.clicked.connect(self.on_ok)
        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_ok)
        btn_layout.addWidget(btn_cancel)
        layout.addRow(btn_layout)

        self.setLayout(layout)
        self.load_products()
        self.selected_variant_id = None
        self.selected_quantity = 0
        self.selected_price = 0.0

    def load_products(self):
        conn = get_connection()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("SELECT product_id, name FROM products ORDER BY name")
            for product_id, name in cur.fetchall():
                self.product_combo.addItem(name, product_id)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
        finally:
            conn.close()

    def load_variants(self):
        self.variant_combo.clear()
        product_id = self.product_combo.currentData()
        if not product_id:
            return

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
            """, (product_id,))
            for variant_id, size_code, price, quantity in cur.fetchall():
                self.variant_combo.addItem(
                    f"{size_code} — {price:.2f} ₽ (остаток: {quantity})",
                    {
                        "variant_id": variant_id,
                        "size_code": size_code,
                        "price": float(price),
                        "quantity": quantity
                    }
                )
            self.on_variant_changed()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
        finally:
            conn.close()

    def on_variant_changed(self):
        data = self.variant_combo.currentData()
        if not data:
            return
        available = data["quantity"]
        if available <= 0:
            self.quantity_spin.setMaximum(0)
            return
        self.quantity_spin.setMaximum(available)
        self.quantity_spin.setValue(1)

    def on_ok(self):
        data = self.variant_combo.currentData()
        if not data:
            QMessageBox.warning(self, "Ошибка", "Выберите вариант")
            return
        qty = self.quantity_spin.value()
        if qty <= 0:
            QMessageBox.warning(self, "Ошибка", "Количество должно быть больше 0")
            return
        if qty > data["quantity"]:
            QMessageBox.warning(self, "Ошибка", f"На складе только {data['quantity']} шт.")
            return

        self.selected_variant_id = data["variant_id"]
        self.selected_quantity = qty
        self.selected_price = data["price"]
        self.accept()


class OrdersTab(QWidget):
    """Вкладка «Заказы» для менеджера и администратора."""

    def __init__(self, role):
        super().__init__()
        self.role = role
        self.selected_order_id = None

        layout = QVBoxLayout()

        layout.addWidget(QLabel("<b>Список заказов</b>"))

        # Таблица заказов
        self.orders_table = QTableWidget()
        self.orders_table.setColumnCount(3)
        self.orders_table.setHorizontalHeaderLabels(["№", "Дата", "Клиент"])
        self.orders_table.cellClicked.connect(self.on_order_selected)
        layout.addWidget(self.orders_table)

        # Таблица состава
        layout.addWidget(QLabel("<b>Состав заказа</b>"))
        self.items_table = QTableWidget()
        self.items_table.setColumnCount(5)
        self.items_table.setHorizontalHeaderLabels(
            ["Товар", "Размер", "Количество", "Цена за ед.", "Сумма"]
        )
        layout.addWidget(self.items_table)

        # Кнопки управления
        btn_layout = QHBoxLayout()
        btn_refresh = QPushButton("Обновить")
        btn_refresh.clicked.connect(self.load_orders)
        btn_new = QPushButton("Создать заказ")
        btn_new.clicked.connect(self.create_order)
        btn_del = QPushButton("Удалить заказ")
        btn_del.clicked.connect(self.delete_order)
        btn_add_item = QPushButton("Добавить позицию")
        btn_add_item.clicked.connect(self.add_item_to_order)
        btn_del_item = QPushButton("Удалить позицию")
        btn_del_item.clicked.connect(self.delete_item_from_order)
        btn_edit_date = QPushButton("Изменить дату заказа")
        btn_edit_date.clicked.connect(self.edit_order_date)

        btn_layout.addWidget(btn_refresh)
        btn_layout.addWidget(btn_new)
        btn_layout.addWidget(btn_del)
        btn_layout.addWidget(btn_add_item)
        btn_layout.addWidget(btn_del_item)
        btn_layout.addWidget(btn_edit_date)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

        # Кнопки, доступные только админу
        if self.role != "admin":
            btn_edit_date.setEnabled(False)
            btn_del_item.setEnabled(False)

        self.load_orders()

    def load_orders(self):
        conn = get_connection()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT o.order_id, o.order_date, u.full_name
                FROM orders o
                JOIN users u ON u.user_id = o.user_id
                ORDER BY o.order_date DESC
            """)
            rows = cur.fetchall()

            self.orders_table.setRowCount(len(rows))
            for i, (order_id, order_date, full_name) in enumerate(rows):
                self.orders_table.setItem(i, 0, QTableWidgetItem(str(order_id)))
                self.orders_table.setItem(
                    i, 1, QTableWidgetItem(order_date.strftime("%Y-%m-%d %H:%M"))
                )
                self.orders_table.setItem(i, 2, QTableWidgetItem(full_name))
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
        finally:
            conn.close()

    def on_order_selected(self, row, column):
        item = self.orders_table.item(row, 0)
        if not item:
            return
        self.selected_order_id = int(item.text())
        self.load_order_items()

    def load_order_items(self):
        if not self.selected_order_id:
            return

        conn = get_connection()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT p.name, pv.size_code, oi.quantity, oi.unit_price,
                       oi.quantity * oi.unit_price AS line_total
                FROM order_items oi
                JOIN product_variants pv ON pv.variant_id = oi.variant_id
                JOIN products p ON p.product_id = pv.product_id
                WHERE oi.order_id = %s
            """, (self.selected_order_id,))
            rows = cur.fetchall()

            self.items_table.setRowCount(len(rows))
            for i, (name, size, qty, price, line_total) in enumerate(rows):
                self.items_table.setItem(i, 0, QTableWidgetItem(name))
                self.items_table.setItem(i, 1, QTableWidgetItem(size))
                self.items_table.setItem(i, 2, QTableWidgetItem(str(qty)))
                self.items_table.setItem(i, 3, QTableWidgetItem(f"{price:.2f} ₽"))
                self.items_table.setItem(i, 4, QTableWidgetItem(f"{line_total:.2f} ₽"))
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
        finally:
            conn.close()

    def create_order(self):
        dialog = AddOrderDialog(self)
        if dialog.exec_() != QDialog.Accepted:
            return

        conn = get_connection()
        if not conn:
            return
        try:
            conn.autocommit = False
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO orders (user_id, order_date) VALUES (%s, %s) RETURNING order_id",
                (dialog.selected_user_id, dialog.selected_date)
            )
            order_id = cur.fetchone()[0]
            conn.commit()
            QMessageBox.information(self, "Успех", f"Заказ №{order_id} создан")
            self.load_orders()
        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Ошибка", str(e))
        finally:
            conn.close()

    def delete_order(self):
        if not self.selected_order_id:
            QMessageBox.warning(self, "Ошибка", "Выберите заказ")
            return

        if QMessageBox.question(
            self, "Удаление",
            f"Удалить заказ №{self.selected_order_id}?",
            QMessageBox.Yes | QMessageBox.No
        ) != QMessageBox.Yes:
            return

        conn = get_connection()
        if not conn:
            return
        try:
            conn.autocommit = False
            cur = conn.cursor()
            cur.execute(
                "DELETE FROM orders WHERE order_id = %s",
                (self.selected_order_id,)
            )
            conn.commit()
            self.selected_order_id = None
            self.items_table.setRowCount(0)
            self.load_orders()
        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Ошибка", str(e))
        finally:
            conn.close()

    def add_item_to_order(self):
        if not self.selected_order_id:
            QMessageBox.warning(self, "Ошибка", "Сначала выберите заказ")
            return

        dialog = AddOrderItemDialog(self)
        if dialog.exec_() != QDialog.Accepted:
            return

        conn = get_connection()
        if not conn:
            return
        try:
            conn.autocommit = False
            cur = conn.cursor()

            # Блокируем остаток и проверяем количество
            cur.execute(
                "SELECT quantity FROM stock_items WHERE variant_id = %s FOR UPDATE",
                (dialog.selected_variant_id,)
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("Вариант не найден")
            available = row[0]
            if dialog.selected_quantity > available:
                raise ValueError(
                    f"Недостаточно товара: доступно {available}, запрошено {dialog.selected_quantity}"
                )

            cur.execute(
                "UPDATE stock_items SET quantity = quantity - %s WHERE variant_id = %s",
                (dialog.selected_quantity, dialog.selected_variant_id)
            )
            cur.execute(
                """INSERT INTO order_items (order_id, variant_id, quantity, unit_price)
                   VALUES (%s, %s, %s, %s)""",
                (self.selected_order_id, dialog.selected_variant_id,
                 dialog.selected_quantity, dialog.selected_price)
            )
            conn.commit()
            self.load_order_items()
        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Ошибка", str(e))
        finally:
            conn.close()

    def delete_item_from_order(self):
        if self.role != "admin":
            QMessageBox.warning(self, "Ошибка", "Только администратор может удалять позиции")
            return

        row = self.items_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите позицию в составе заказа")
            return

        conn = get_connection()
        if not conn:
            return
        try:
            conn.autocommit = False
            cur = conn.cursor()

            # Узнаём variant_id и quantity удаляемой позиции
            cur.execute("""
                SELECT oi.variant_id, oi.quantity
                FROM order_items oi
                WHERE oi.order_id = %s
                ORDER BY oi.item_id
                OFFSET %s LIMIT 1
            """, (self.selected_order_id, row))
            item_row = cur.fetchone()
            if not item_row:
                raise ValueError("Позиция не найдена")

            variant_id, qty = item_row

            # Возвращаем остаток на склад
            cur.execute(
                "UPDATE stock_items SET quantity = quantity + %s WHERE variant_id = %s",
                (qty, variant_id)
            )
            # Удаляем позицию (по order_id + variant_id + quantity — упрощённо)
            cur.execute("""
                DELETE FROM order_items
                WHERE order_id = %s AND variant_id = %s AND quantity = %s
            """, (self.selected_order_id, variant_id, qty))

            conn.commit()
            self.load_order_items()
            QMessageBox.information(self, "Успех", "Позиция удалена, остаток возвращён")
        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Ошибка", str(e))
        finally:
            conn.close()

    def edit_order_date(self):
        if self.role != "admin":
            QMessageBox.warning(self, "Ошибка", "Только администратор может менять дату")
            return

        if not self.selected_order_id:
            QMessageBox.warning(self, "Ошибка", "Выберите заказ")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Изменить дату заказа")
        layout = QFormLayout(dialog)

        date_edit = QDateEdit()
        date_edit.setCalendarPopup(True)
        date_edit.setDate(QDate.currentDate())
        layout.addRow("Новая дата:", date_edit)

        btn_ok = QPushButton("Сохранить")
        btn_ok.clicked.connect(dialog.accept)
        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(dialog.reject)
        layout.addRow(btn_ok, btn_cancel)

        if dialog.exec_() != QDialog.Accepted:
            return

        new_date = date_edit.date().toPyDate()

        conn = get_connection()
        if not conn:
            return
        try:
            conn.autocommit = False
            cur = conn.cursor()
            cur.execute(
                "UPDATE orders SET order_date = %s WHERE order_id = %s",
                (new_date, self.selected_order_id)
            )
            conn.commit()
            self.load_orders()
            QMessageBox.information(self, "Успех", "Дата заказа изменена")
        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Ошибка", str(e))
        finally:
            conn.close()