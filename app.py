
import streamlit as st
import pandas as pd

from conexion import (
    supabase,
    obtener_medicamentos,
    obtener_clientes,
    obtener_ventas
)

st.set_page_config(
    page_title="Farmacia - Sistema de Ventas",
    page_icon="💊",
    layout="wide"
)

st.title("💊 FARMACIA")
st.subheader("Sistema de Ventas")

opcion = st.sidebar.radio(
    "MENÚ PRINCIPAL",
    [
        "Inicio",
        "Medicamentos",
        "Clientes",
        "Nueva venta",
        "Historial de ventas"
    ]
)

try:
    medicamentos = obtener_medicamentos()
    clientes = obtener_clientes()
    ventas = obtener_ventas()

    if opcion == "Inicio":
        st.header("Panel principal")

        c1, c2, c3 = st.columns(3)
        c1.metric("Medicamentos", len(medicamentos))
        c2.metric("Clientes", len(clientes))
        c3.metric("Ventas", len(ventas))

        st.success("Sistema conectado con Supabase.")

    elif opcion == "Medicamentos":
        st.header("💊 Gestión de medicamentos")

        st.subheader("Registrar medicamento")

        with st.form("form_medicamento"):
            nombre = st.text_input("Nombre del medicamento")
            principio = st.text_input("Principio activo")
            registro = st.text_input("Registro sanitario")
            procedencia = st.text_input("Procedencia")
            precio = st.number_input(
                "Precio de venta (S/)",
                min_value=0.01,
                step=0.50
            )
            stock = st.number_input(
                "Stock inicial",
                min_value=0,
                step=1
            )

            guardar = st.form_submit_button("Registrar medicamento")

            if guardar:
                if not nombre or not principio or not registro:
                    st.warning("Completa los campos obligatorios.")
                else:
                    supabase.table("medicamentos").insert({
                        "nombre": nombre,
                        "principio_activo": principio,
                        "registro_sanitario": registro,
                        "procedencia": procedencia,
                        "sector": "Ventas",
                        "precio_venta": precio,
                        "stock": stock
                    }).execute()

                    st.success("Medicamento registrado correctamente.")
                    st.rerun()

        st.divider()
        st.subheader("Medicamentos registrados")

        st.dataframe(
            pd.DataFrame(medicamentos),
            use_container_width=True,
            hide_index=True
        )

    elif opcion == "Clientes":
        st.header("👥 Gestión de clientes")

        st.subheader("Registrar cliente")

        with st.form("form_cliente"):
            nombres = st.text_input("Nombres completos")
            dni = st.text_input("DNI", max_chars=8)
            telefono = st.text_input("Teléfono")
            correo = st.text_input("Correo")
            direccion = st.text_input("Dirección")

            guardar = st.form_submit_button("Registrar cliente")

            if guardar:
                if not nombres or len(dni) != 8 or not dni.isdigit():
                    st.warning("Ingresa nombres y un DNI válido de 8 dígitos.")
                else:
                    supabase.table("clientes").insert({
                        "nombres": nombres,
                        "dni": dni,
                        "telefono": telefono,
                        "correo": correo,
                        "direccion": direccion
                    }).execute()

                    st.success("Cliente registrado correctamente.")
                    st.rerun()

        st.divider()
        st.subheader("Clientes registrados")

        st.dataframe(
            pd.DataFrame(clientes),
            use_container_width=True,
            hide_index=True
        )

    elif opcion == "Nueva venta":
        st.header("🛒 Registrar nueva venta")

        if not medicamentos or not clientes:
            st.warning("Primero registra medicamentos y clientes.")
        else:
            clientes_activos = {
                c["nombres"]: c for c in clientes
            }

            medicamentos_disponibles = {
                f'{m["nombre"]} - Stock: {m["stock"]}': m
                for m in medicamentos
                if m["estado"] and m["stock"] > 0
            }

            if not medicamentos_disponibles:
                st.warning("No hay medicamentos disponibles en stock.")
            else:
                with st.form("form_venta"):
                    cliente_nombre = st.selectbox(
                        "Seleccionar cliente",
                        list(clientes_activos.keys())
                    )

                    medicamento_nombre = st.selectbox(
                        "Seleccionar medicamento",
                        list(medicamentos_disponibles.keys())
                    )

                    medicamento = medicamentos_disponibles[
                        medicamento_nombre
                    ]

                    cantidad = st.number_input(
                        "Cantidad",
                        min_value=1,
                        max_value=int(medicamento["stock"]),
                        step=1
                    )

                    precio = float(medicamento["precio_venta"])
                    total = precio * cantidad

                    st.write(f"Precio unitario: S/ {precio:.2f}")
                    st.write(f"**Total: S/ {total:.2f}**")

                    metodo = st.selectbox(
                        "Método de pago",
                        ["Efectivo", "Yape", "Plin", "Tarjeta"]
                    )

                    confirmar = st.form_submit_button("Confirmar venta")

                    if confirmar:
                        cliente = clientes_activos[cliente_nombre]

                        try:
                            nueva_venta = supabase.table("ventas").insert({
                                "id_cliente": cliente["id_cliente"],
                                "metodo_pago": metodo,
                                "total": total
                            }).execute()

                            venta = nueva_venta.data[0]

                            supabase.table("detalle_ventas").insert({
                                "id_venta": venta["id_venta"],
                                "id_medicamento": medicamento["id_medicamento"],
                                "cantidad": int(cantidad),
                                "precio_unitario": precio,
                                "subtotal": total
                            }).execute()

                            supabase.table("medicamentos").update({
                                "stock": int(medicamento["stock"]) - int(cantidad)
                            }).eq(
                                "id_medicamento",
                                medicamento["id_medicamento"]
                            ).execute()

                            st.success(
                                f"Venta registrada. Total: S/ {total:.2f}"
                            )
                            st.rerun()

                        except Exception as error:
                            st.error("No se pudo completar la venta.")
                            st.exception(error)

    elif opcion == "Historial de ventas":
        st.header("🧾 Historial de ventas")

        if ventas:
            st.dataframe(
                pd.DataFrame(ventas),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("Todavía no hay ventas registradas.")

except Exception as error:
    st.error("Ocurrió un problema con el sistema.")
    st.exception(error)
