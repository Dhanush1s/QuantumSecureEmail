import os
import random
import hashlib
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad


# ------------------------------------------------------
# Quantum-Inspired Key Generation
# ------------------------------------------------------

def computeQuantumKeys(input_data):
    """
    This function simulates quantum-inspired key generation.

    It does not use real quantum hardware.
    It creates random bits inspired by BB84-style key generation
    and converts them into a 128-bit AES key.
    """

    random_bits = ""

    for i in range(256):
        sender_bit = random.choice(["0", "1"])
        sender_basis = random.choice(["+", "x"])
        receiver_basis = random.choice(["+", "x"])

        # In BB84, only matching basis values are used
        if sender_basis == receiver_basis:
            random_bits += sender_bit

    # If matching bits are less, add more secure random bits
    while len(random_bits) < 128:
        random_bits += random.choice(["0", "1"])

    # Convert quantum-inspired bits into AES key
    key_material = random_bits.encode() + hashlib.sha256(input_data).digest()

    # AES-128 key = 16 bytes
    aes_key = hashlib.sha256(key_material).digest()[:16]

    return aes_key


# ------------------------------------------------------
# AES Encryption
# ------------------------------------------------------

def quantumEncryptMessage(data, key, output_file):
    """
    Encrypts data using AES CBC mode.

    File format:
    First 16 bytes  -> AES key
    Next 16 bytes   -> IV
    Remaining bytes -> Cipher text
    """

    try:
        folder = os.path.dirname(output_file)

        if folder and not os.path.exists(folder):
            os.makedirs(folder)

        cipher = AES.new(key, AES.MODE_CBC)
        cipher_text = cipher.encrypt(pad(data, AES.block_size))

        with open(output_file, "wb") as file:
            file.write(key)
            file.write(cipher.iv)
            file.write(cipher_text)

        return True

    except Exception as e:
        print("Encryption Error:", e)
        return False


# ------------------------------------------------------
# AES Decryption
# ------------------------------------------------------

def quantumDecryptMessage(input_file):
    """
    Decrypts AES encrypted data from file.

    Reads:
    First 16 bytes  -> AES key
    Next 16 bytes   -> IV
    Remaining bytes -> Cipher text
    """

    try:
        with open(input_file, "rb") as file:
            encrypted_data = file.read()

        key = encrypted_data[:16]
        iv = encrypted_data[16:32]
        cipher_text = encrypted_data[32:]

        cipher = AES.new(key, AES.MODE_CBC, iv)
        plain_text = unpad(cipher.decrypt(cipher_text), AES.block_size)

        return plain_text

    except Exception as e:
        print("Decryption Error:", e)
        raise e