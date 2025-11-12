import streamlit as st
from PIL import Image
from io import BytesIO
from stegano import lsb
from cryptography.fernet import Fernet
import base64, hashlib, datetime, zipfile, io, requests, json
from streamlit_lottie import st_lottie

# -----------------------------------
# PAGE CONFIG
# -----------------------------------
st.set_page_config(page_title="🕵️‍♂️ SteganoPro", layout="wide")

# -----------------------------------
# LOAD LOTTIE ANIMATION
# -----------------------------------
def load_lottie_url(url: str):
    r = requests.get(url)
    if r.status_code != 200:
        return None
    return r.json()

# Message Encryption Animation
lottie_encryption = load_lottie_url("https://assets8.lottiefiles.com/packages/lf20_hp09atmh.json")

# -----------------------------------
# ENCRYPTION KEY HELPER
# -----------------------------------
def password_to_key(password: str) -> bytes:
    digest = hashlib.sha256(password.encode()).digest()
    return base64.urlsafe_b64encode(digest)

# -----------------------------------
# APP NAVIGATION
# -----------------------------------
if "page" not in st.session_state:
    st.session_state.page = "home"

# HOME PAGE
if st.session_state.page == "home":
    st.markdown("<h1 style='text-align:center; font-size:55px; color:#00bfff;'>🕵️‍♂️ SteganoPro</h1>", unsafe_allow_html=True)
    st.markdown("<h4 style='text-align:center; color:white; background-color:#333; padding:10px; border-radius:10px;'>Select what you’d like to do below</h4>", unsafe_allow_html=True)

    # Center layout
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st_lottie(lottie_encryption, height=300, key="encryption")
        st.write("")
        encode_btn = st.button("🔐 Encode Message", use_container_width=True)
        decode_btn = st.button("🔎 Decode Message", use_container_width=True)

        st.markdown(
            """
            <style>
            .stButton>button {
                background-color:#007bff;
                color:white;
                border:none;
                border-radius:12px;
                font-size:22px;
                padding:15px 30px;
                margin:10px 0;
                font-weight:bold;
                transition:0.3s;
            }
            .stButton>button:hover {
                background-color:#0056b3;
                transform:scale(1.05);
            }
            </style>
            """,
            unsafe_allow_html=True
        )

    if encode_btn:
        st.session_state.page = "encode"
        st.rerun()
    elif decode_btn:
        st.session_state.page = "decode"
        st.rerun()

# -----------------------------------
# ENCODE PAGE
# -----------------------------------
elif st.session_state.page == "encode":
    st.markdown("<h2 style='text-align:center; color:#007bff;'>🔐 Encode Message</h2>", unsafe_allow_html=True)

    encode_mode = st.radio("Select Encoding Mode:", ["Single Image", "Multiple Images"], horizontal=True)
    st.markdown(
        "<style>.stRadio label {font-size:22px; font-weight:bold;}</style>",
        unsafe_allow_html=True
    )

    secret_text = st.text_area("💬 Enter Secret Message:", placeholder="Type your secret message here...")
    password = st.text_input("🔑 Encryption Password:", type="password")

    if encode_mode == "Single Image":
        image_to_encode = st.file_uploader("📤 Upload an Image", type=["png", "jpg", "jpeg"])
        if image_to_encode and secret_text and password:
            if st.button("✨ Encode & Encrypt"):
                try:
                    key = password_to_key(password)
                    cipher = Fernet(key)
                    encrypted_message = cipher.encrypt(secret_text.encode()).decode()
                    image = Image.open(image_to_encode)
                    encoded_image = lsb.hide(image, encrypted_message)

                    buf = BytesIO()
                    encoded_image.save(buf, format="PNG")
                    byte_img = buf.getvalue()

                    st.success("✅ Message successfully hidden inside image!")
                    st.image(encoded_image, caption="Encoded Image Preview", use_container_width=True)
                    st.download_button(
                        label="⬇️ Download Encoded Image",
                        data=byte_img,
                        file_name=f"encoded_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png",
                        mime="image/png"
                    )
                except Exception as e:
                    st.error(f"⚠️ Error: {e}")

    else:  # Multiple Images
        uploaded_files = st.file_uploader("📤 Upload Multiple Images", type=["png", "jpg", "jpeg"], accept_multiple_files=True)
        if uploaded_files and secret_text and password:
            if st.button("🚀 Encode All"):
                try:
                    key = password_to_key(password)
                    cipher = Fernet(key)
                    encrypted_message = cipher.encrypt(secret_text.encode()).decode()

                    zip_buffer = io.BytesIO()
                    with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED) as zipf:
                        for i, uploaded in enumerate(uploaded_files):
                            image = Image.open(uploaded)
                            encoded_img = lsb.hide(image, encrypted_message)
                            img_bytes = io.BytesIO()
                            encoded_img.save(img_bytes, format="PNG")
                            zipf.writestr(f"encoded_{i+1}.png", img_bytes.getvalue())

                    st.success(f"✅ Encoded {len(uploaded_files)} images successfully!")
                    st.download_button(
                        label="⬇️ Download Encoded ZIP",
                        data=zip_buffer.getvalue(),
                        file_name=f"encoded_batch_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                        mime="application/zip"
                    )
                except Exception as e:
                    st.error(f"⚠️ Error: {e}")

    if st.button("⬅️ Back to Home"):
        st.session_state.page = "home"
        st.rerun()

# -----------------------------------
# DECODE PAGE
# -----------------------------------
elif st.session_state.page == "decode":
    st.markdown("<h2 style='text-align:center; color:#28a745;'>🔎 Decode Message</h2>", unsafe_allow_html=True)

    decode_mode = st.radio("Select Decoding Mode:", ["Single Image", "Multiple Images"], horizontal=True)
    st.markdown(
        "<style>.stRadio label {font-size:22px; font-weight:bold;}</style>",
        unsafe_allow_html=True
    )

    decode_password = st.text_input("🔑 Enter Password:", type="password")

    if decode_mode == "Single Image":
        image_to_decode = st.file_uploader("📥 Upload Encoded Image", type=["png", "jpg", "jpeg"])
        if image_to_decode and decode_password:
            if st.button("🔓 Decode & Decrypt"):
                try:
                    image = Image.open(image_to_decode)
                    hidden_data = lsb.reveal(image)
                    if hidden_data is None:
                        st.error("❌ No hidden message found.")
                    else:
                        key = password_to_key(decode_password)
                        cipher = Fernet(key)
                        decrypted_message = cipher.decrypt(hidden_data.encode()).decode()
                        st.success("✅ Message successfully decrypted!")
                        st.text_area("📜 Decoded Message:", decrypted_message, height=150)
                        st.download_button(
                            label="💾 Download Message",
                            data=decrypted_message,
                            file_name=f"decoded_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                            mime="text/plain"
                        )
                except Exception:
                    st.error("🔐 Incorrect password or corrupted image.")

    else:  # Multiple decode
        zip_file = st.file_uploader("📥 Upload ZIP of Encoded Images", type=["zip"])
        if zip_file and decode_password:
            if st.button("🚀 Decode All"):
                try:
                    key = password_to_key(decode_password)
                    cipher = Fernet(key)
                    zip_buffer = io.BytesIO(zip_file.read())
                    messages = {}

                    with zipfile.ZipFile(zip_buffer, 'r') as zipf:
                        for file_name in zipf.namelist():
                            img_data = zipf.read(file_name)
                            image = Image.open(io.BytesIO(img_data))
                            hidden_data = lsb.reveal(image)
                            if hidden_data:
                                try:
                                    decrypted_message = cipher.decrypt(hidden_data.encode()).decode()
                                    messages[file_name] = decrypted_message
                                except:
                                    messages[file_name] = "❌ Failed to decrypt (wrong password?)"
                            else:
                                messages[file_name] = "❌ No hidden message found"

                    st.success(f"✅ Decoded {len(messages)} images!")
                    for fname, msg in messages.items():
                        st.write(f"**{fname}:** {msg}")

                    combined_text = "\n\n".join([f"{fname}: {msg}" for fname, msg in messages.items()])
                    st.download_button(
                        label="💾 Download All Messages",
                        data=combined_text,
                        file_name=f"decoded_messages_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                        mime="text/plain"
                    )
                except Exception as e:
                    st.error(f"⚠️ Error: {e}")

    if st.button("⬅️ Back to Home"):
        st.session_state.page = "home"
        st.rerun()
