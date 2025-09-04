import email
import os
import json
import re
from django.views.decorators.csrf import csrf_exempt
from .rag import main
from django.utils.timezone import now
from django.contrib.auth.hashers import make_password, check_password
from urllib.parse import unquote
from django.conf import settings
from django.http import JsonResponse, FileResponse
from datetime import datetime
import shutil
import uuid
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from django.http import JsonResponse
import google.generativeai as genai
from sentence_transformers import SentenceTransformer


USERS_FILE = os.path.join("data", "users.json")

def load_users():
    if not os.path.exists(USERS_FILE):
        return []
    with open(USERS_FILE, "r") as f:
        return json.load(f)

def save_users(users):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)

#login signup
@csrf_exempt
def signup(request):
    if request.method != "POST":
        return JsonResponse({"error": "Only POST allowed."}, status=405)

    try:
        data = json.loads(request.body)
        email = data.get("email")
        password = data.get("password")
        username = data.get("username")
    except:
        return JsonResponse({"error": "Invalid JSON."}, status=400)

    if not email or not password or not username:
        return JsonResponse({"error": "Email, username and password required."}, status=400)

    users = load_users()
    if any(u["email"] == email for u in users):
        return JsonResponse({"error": "User already exists."}, status=409)

    hashed_password = make_password(password)
    new_user = {
        "email": email,
        "username": username,
        "password": password,
        "created_at": now().isoformat()
    }
    users.append(new_user)
    save_users(users)

    return JsonResponse({"message": "User registered successfully."})

@csrf_exempt
def login(request):
    if request.method != "POST":
        return JsonResponse({"error": "Only POST requests are allowed."}, status=405)

    data = json.loads(request.body)
    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return JsonResponse({"error": "Email and password are required."}, status=400)

    with open(USERS_FILE, "r") as f:
        users = json.load(f)

    # Search for user with matching email and password (plain text)
    for user in users:
        if user["email"] == email and user["password"] == password:
            return JsonResponse({
                "message": "Login successful",
                "user": {
                    "username": user["username"],
                    "email": user["email"]
                }
            }, status=200)

    # No match found
    return JsonResponse({"error": "Invalid credentials."}, status=401)



#FOLDER THINGSSS
def sanitize_folder_name(name):
    if not isinstance(name, str):
        return ""
    # Replace illegal Windows characters with underscore
    return re.sub(r'[<>:"/\\|?*]', "_", name).strip()

@csrf_exempt
def create_folder(request):
    if request.method != "POST":
        return JsonResponse({"error": "Only POST method allowed."}, status=405)

    try:
        print("Creating folder")
        data = json.loads(request.body)
        email = data.get("email")
        folder_name = sanitize_folder_name(data.get("folder_name"))
        path = data.get("path", "")
        print('path', len(path))
    except:
        return JsonResponse({"error": "Invalid JSON."}, status=400)


    if not email or not folder_name:
        return JsonResponse({"error": "Email and folder name required."}, status=400)

    # Load all users
    if not os.path.exists(USERS_FILE):
        return JsonResponse({"error": "No users found."}, status=500)

    with open(USERS_FILE, "r") as f:
        users = json.load(f)

    # Find the user by email
    user_found = None
    for user in users:
        if user["email"] == email:
            user_found = user
            break

    if not user_found:
        return JsonResponse({"error": "User not found."}, status=404)

    # Ensure the user has a folders array
    if "folders" not in user_found:
        user_found["folders"] = []

    # Navigate to the correct nested path in user JSON
    folders = user_found["folders"]
    full_disk_path = os.path.join("data", "uploads", email)

    if path:
        parts = path.split("/")
        for part in parts:
            full_disk_path = os.path.join("data", "uploads", email, part)

            # Find or raise error for folder in user data
            folder_obj = next((f for f in folders if f["name"] == part), None)
            if not folder_obj:
                return JsonResponse({"error": f"Folder '{part}' not found in path."}, status=404)

            if "folders" not in folder_obj:
                folder_obj["folders"] = []

            folders = folder_obj["folders"]

    # Final full path for new folder
    new_folder_path = os.path.join(full_disk_path, folder_name)
    print(f"Creating folder at: {new_folder_path}")

    # Check if folder already exists in JSON
    if any(f["name"] == folder_name for f in folders):
        return JsonResponse({"error": "Folder already exists."}, status=409)

    # Create folder on disk
    try:
        os.makedirs(new_folder_path, exist_ok=True)
    except Exception as e:
        return JsonResponse({"error": f"Failed to create folder: {str(e)}"}, status=500)

    # Update user's folder tree in JSON
    folders.append({
        "name": folder_name,
        "created_at": now().isoformat(),
        "files": [],
        "folders": [],
        "shared_with": []
    })

    # Save updated user data
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)

    return JsonResponse({"message": f"Folder '{folder_name}' created inside '{path}'."})

@csrf_exempt
def get_folders(request):

    if request.method != "GET":
        return JsonResponse({"error": "Only GET method allowed"}, status=405)

    email = request.GET.get("email")
    raw_path = request.GET.get("path", "")
    path = unquote(raw_path).strip("/")  # e.g. "cwef/folder1"

    if not email:
        return JsonResponse({"error": "Email is required."}, status=400)

    # Load users JSON
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    users_file = os.path.join(base_dir, "data", "users.json")

    try:
        with open(users_file, "r") as f:
            users = json.load(f)
    except FileNotFoundError:
        return JsonResponse({"error": "Users file not found."}, status=404)

    user = next((u for u in users if u["email"] == email), None)
    if not user:
        return JsonResponse({"error": "User not found."}, status=404)

    # Traverse the folder path
    folders = user.get("folders", [])
    if path:
        for segment in path.split("/"):
            folder = next((f for f in folders if f["name"] == segment), None)
            if not folder:
                return JsonResponse({"folders": []})
            folders = folder.get("folders", [])

    # Return only the folder names at the current level
    response_data = [{"name": f["name"]} for f in folders]
    return JsonResponse({"folders": response_data})

@csrf_exempt
def rename_folder(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST method allowed'}, status=405)
    try:
        data = json.loads(request.body)
        email = data.get('email')
        path = data.get('path', '')  # e.g., "Work/Projects"
        old_name = data.get('old_name')
        new_name = data.get('new_name')
        print(data)

        if not all([email, old_name, new_name]):
            return JsonResponse({'error': 'Missing required fields.'}, status=400)

        users = load_users()
        user = next((u for u in users if u['email'] == email), None)
        if not user:
            return JsonResponse({'error': 'User not found.'}, status=404)

        folders = user.get('folders', [])
        folder_parts = [p for p in path.split("/") if p] if path else []
        parent_folders = folders

        # Traverse to parent folder
        for part in folder_parts:
            folder = next((f for f in parent_folders if f["name"] == part), None)
            if not folder:
                return JsonResponse({'error': f"Folder '{part}' not found."}, status=404)
            parent_folders = folder.get("folders", [])

        # Find and rename the folder
        folder_to_rename = next((f for f in parent_folders if f["name"] == old_name), None)
        if not folder_to_rename:
            return JsonResponse({'error': 'Folder not found.'}, status=404)
        folder_to_rename["name"] = new_name

        # Rename on disk
        base_path = os.path.join("data", "uploads", email, *folder_parts)
        old_path = os.path.join(base_path, old_name)
        new_path = os.path.join(base_path, new_name)
        if os.path.exists(old_path):
            os.rename(old_path, new_path)

        #  Also update shared users
        path_list = path.split("/") if path.strip() else []
        print("path_list:", path_list)
        shared_with = folder_to_rename.get("shared_with", [])
        for shared_entry in shared_with:
            shared_email = shared_entry.get("email")
            if not shared_email:
                continue
            shared_user = next((u for u in users if u['email'] == shared_email), None)
            if shared_user:
                shared_folders = shared_user.get('shared_folders', [])

                # Traverse shared folders recursively and update name
                def update_shared_folder(folders):
                    for f in folders:
                        if (
                            f.get("owner_email") == email and
                            f.get("name") == old_name and
                            f.get("path", []) == path_list

                        ):
                            f["name"] = new_name
                        if "folders" in f:
                            update_shared_folder(f["folders"])

                update_shared_folder(shared_folders)
        print(path)
        save_users(users)

        return JsonResponse({'message': 'Folder renamed successfully.'})

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
def share_folder(request):
    print("⏩ Sharing folder endpoint hit")

    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST method allowed'}, status=405)

    try:
        print(" Reading request body")
        data = json.loads(request.body)
        owner_email = data.get('from')
        receiver_email = data.get('to')
        path = data.get('path', [])
        name = data.get('name')
        permission = data.get('permission', 'view')

        print(f" Data received: {data}")

        if not all([owner_email, receiver_email, name]):
            return JsonResponse({'error': 'Missing required fields'}, status=400)

        with open(USERS_FILE, 'r') as f:
            users = json.load(f)

        owner = next((u for u in users if u['email'] == owner_email), None)
        if not owner:
            return JsonResponse({'error': 'Owner not found'}, status=404)

        receiver = next((u for u in users if u['email'] == receiver_email), None)
        if not receiver:
            return JsonResponse({'error': 'Receiver not found'}, status=404)

        # Traverse to parent folder
        current = owner
        for p in path:
            current = next((f for f in current['folders'] if f['name'] == p), None)
            if current is None:
                return JsonResponse({'error': f'Invalid path: {p}'}, status=400)

        folder = next((f for f in current['folders'] if f['name'] == name), None)
        if not folder:
            return JsonResponse({'error': 'Folder not found'}, status=404)

        shared_folder = { 
            'owner_email': owner_email,
            'path': path,
            'name': name,
            'permission': permission
        }

        if 'shared_folders' not in receiver:
            receiver['shared_folders'] = []

        already_shared = any(
            item['owner_email'] == owner_email and
            item['path'] == path and
            item['name'] == name
            for item in receiver['shared_folders']
        )

        if already_shared:
            return JsonResponse({'message': 'Folder already shared'}, status=200)

        receiver['shared_folders'].append(shared_folder)

        #  Update sender's folder `shared_with`
        if 'shared_with' not in folder:
            folder['shared_with'] = []

        already_added = any(
            sw['email'] == receiver_email for sw in folder['shared_with']
        )

        if not already_added:
            folder['shared_with'].append({
                'email': receiver_email,
                'permission': permission
            })

        with open(USERS_FILE, 'w') as f:
            json.dump(users, f, indent=2)

        return JsonResponse({'message': 'Folder shared successfully'})

    except Exception as e:
        print(f" Error occurred: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
def delete_folder(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST method allowed'}, status=405)

    try:
        data = json.loads(request.body)
        email = data.get('email')
        path = data.get('path', [])
        name = data.get('name')

        # Load users.json
        with open(USERS_FILE, 'r') as f:
            users = json.load(f)

        # Find the current user
        user = next((u for u in users if u['email'] == email), None)
        if not user:
            return JsonResponse({'error': 'User not found'}, status=404)

        # Traverse into the folder structure to reach the parent folder
        current = user
        for p in path:
            current = next((f for f in current['folders'] if f['name'] == p), None)
            if current is None:
                return JsonResponse({'error': 'Invalid path'}, status=400)

        # Delete folder from disk
        folder_path = os.path.join('data', 'uploads', email, *path, name)
        if os.path.exists(folder_path):
            import shutil
            shutil.rmtree(folder_path)

        # Remove folder from user's folders
        current['folders'] = [f for f in current['folders'] if f['name'] != name]

        # Remove shared references from other users
        for u in users:
            u['shared_folders'] = [
                item for item in u.get('shared_folders', [])
                if not (item['path'] == path and item['name'] == name)
            ]

        # Save updated users.json
        with open(USERS_FILE, 'w') as f:
            json.dump(users, f, indent=2)

        return JsonResponse({'message': 'Folder deleted successfully'})

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)



#FILE THINGSS
@csrf_exempt
def upload_file(request):
    if request.method != "POST":
        return JsonResponse({"error": "Only POST method is allowed"}, status=405)

    # Get required values
    email = request.POST.get("email")
    path = request.POST.get("path", "")  # e.g. "Folder1/Subfolder2"
    uploaded_file = request.FILES.get("file")

    # Validate required fields
    if not email or not uploaded_file:
        return JsonResponse({"error": "Missing email or file"}, status=400)

    print(f"User: {email}, Path: {path}, File: {uploaded_file.name}")

    # Create user upload directory path
    user_dir = os.path.join("data", "uploads", sanitize_folder_name(email))
    folder_parts = [sanitize_folder_name(p) for p in path.split("/") if p]

    for part in folder_parts:
        user_dir = os.path.join(user_dir, part)

    os.makedirs(user_dir, exist_ok=True)

    # Save file to disk
    file_path = os.path.join(user_dir, uploaded_file.name)
    with open(file_path, "wb+") as f:
        for chunk in uploaded_file.chunks():
            f.write(chunk)

    # Load users
    with open(USERS_FILE, "r") as f:
        users = json.load(f)

    # Find the user
    user = next((u for u in users if u["email"] == email), None)
    if not user:
        return JsonResponse({"error": "User not found"}, status=404)

    # Navigate to target folder in user's JSON structure
    current = user
    folders = current.get("folders", [])

    if folder_parts:
        for part in folder_parts:
            match = next((f for f in folders if f["name"] == part), None)
            if not match:
                return JsonResponse({"error": f"Folder '{part}' not found."}, status=404)

            if "folders" not in match:
                match["folders"] = []
            if "files" not in match:
                match["files"] = []

            current = match
            folders = current["folders"]

        # Append file to target folder
        if "files" not in current:
            current["files"] = []

        current["files"].append({
            "name": uploaded_file.name,
            "shared_with": [],
            "created_at": datetime.now().isoformat()
        })

    else:
        # If file is uploaded to root
        if "files" not in user:
            user["files"] = []

        user["files"].append({
            "name": uploaded_file.name,
            "shared_with": [],
            "created_at": datetime.now().isoformat()
        })

    # Save updated users.json
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)

    return JsonResponse({"message": "File uploaded and user updated successfully."})

@csrf_exempt
def get_files(request):

    email = request.GET.get("email")
    path = request.GET.get("path", "")  # optional nested path

    if not email:
        return JsonResponse({"error": "Missing email"}, status=400)

    base_path = os.path.join("data", "uploads", email)

    # Add nested folder path if provided
    if path:
        for part in path.split("/"):
            clean_part = part.strip().replace("\\", "").replace("/", "")
            base_path = os.path.join(base_path, clean_part)

    if not os.path.exists(base_path):
        return JsonResponse({"error": "Folder not found"}, status=404)

    # List files only (exclude folders)
    file_list = []
    for item in os.listdir(base_path):
        item_path = os.path.join(base_path, item)
        if os.path.isfile(item_path):
            file_info = {
                "name": item,
                "type": os.path.splitext(item)[1][1:],  # e.g. pdf, jpg
                "size": os.path.getsize(item_path),      # in bytes
                "last_modified": os.path.getmtime(item_path)  # timestamp (can convert on frontend)
            }
            file_list.append(file_info)

    return JsonResponse({"files": file_list})

@csrf_exempt
def rename_file(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST method allowed.'}, status=405)

    try:
        data = json.loads(request.body)
        email = data.get('email')
        path = data.get('path', '')  # e.g., "Work/Projects"
        old_name = data.get('old_name')
        new_name = data.get('new_name')

        if not all([email, old_name, new_name]):
            return JsonResponse({'error': 'Missing required fields.'}, status=400)

        users = load_users()
        user = next((u for u in users if u['email'] == email), None)
        if not user:
            return JsonResponse({'error': 'User not found.'}, status=404)

        # 🔁 Step 1: Rename in user's folder structure
        folder_parts = [p for p in path.split("/") if p] if path else []
        folders = user.get('folders', [])
        current_folder = user
        files = user.get('files', [])

        for part in folder_parts:
            current_folder = next((f for f in folders if f["name"] == part), None)
            if not current_folder:
                return JsonResponse({'error': f"Folder '{part}' not found."}, status=404)
            folders = current_folder.get("folders", [])
            files = current_folder.get("files", [])

        renamed = False
        for idx, file in enumerate(files):
            if isinstance(file, dict) and file.get("name") == old_name:
                files[idx]["name"] = new_name
                renamed = True
                break
            elif isinstance(file, str) and file == old_name:
                files[idx] = new_name
                renamed = True
                break

        if not renamed:
            return JsonResponse({'error': 'File not found.'}, status=404)

        # 🔁 Step 2: Rename file on disk
        base_path = os.path.join("data", "uploads", email, *folder_parts)
        old_path = os.path.join(base_path, old_name)
        new_path = os.path.join(base_path, new_name)
        if os.path.exists(old_path):
            os.rename(old_path, new_path)

        # 🔁 Step 3: Update in shared_files across all users
        for u in users:
            for shared in u.get("shared_files", []):
                if shared.get("from") == email and shared.get("name") == old_name and shared.get("path", [])[-1] == old_name:
                    shared["name"] = new_name
                    shared["path"][-1] = new_name

        save_users(users)
        return JsonResponse({'message': 'File renamed successfully.'})

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
def delete_file(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST method allowed'}, status=405)

    try:
        data = json.loads(request.body)
        print(data)
        email = data.get('email')
        path = data.get('path', [])
        name = data.get('name')

        with open(USERS_FILE, 'r') as f:
            users = json.load(f)

        # --- Find requesting user ---
        user = next((u for u in users if u['email'] == email), None)
        if not user:
            return JsonResponse({'error': 'User not found'}, status=404)

        # --- Traverse to target folder ---
        current = user
        for folder_name in path:
            current = next((f for f in current['folders'] if f['name'] == folder_name), None)
            if not current:
                return JsonResponse({'error': 'Invalid path'}, status=400)

        # --- Remove file from disk ---
        file_path = os.path.join('data', 'uploads', email, *path, name)
        if os.path.exists(file_path):
            os.remove(file_path)

        # --- Remove file from user's files array ---
        original_count = len(current['files'])
        current['files'] = [f for f in current['files'] if f['name'] != name]
        if len(current['files']) == original_count:
            return JsonResponse({'error': 'File not found in JSON'}, status=404)

        # --- Remove from all users' shared_files ---
        for u in users:
            u['shared_files'] = [
                item for item in u.get('shared_files', [])
                if not (
                    item.get('path') == path + [name] and
                    item.get('name') == name and
                    item.get('from') == email
                )
            ]

        # --- Save updated users.json ---
        with open(USERS_FILE, 'w') as f:
            json.dump(users, f, indent=2)

        return JsonResponse({'message': 'File deleted successfully'})

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
def share_file(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid method'}, status=405)

    try:
        data = json.loads(request.body)
        from_email = data['from']
        to_email = data['to']
        path = data['path']  # full path list to the file
        permission = data['permission']
        name = data.get('name')  # optional name override
    except Exception as e:
        return JsonResponse({'error': 'Invalid data'}, status=400)

    users = load_users()
    owner = next((u for u in users if u['email'] == from_email), None)
    target = next((u for u in users if u['email'] == to_email), None)

    if not owner or not target:
        return JsonResponse({'error': 'User not found'}, status=404)

    if not path:
        return JsonResponse({'error': 'Path required'}, status=400)

    # Traverse to get target file
    current_folder = owner
    for p in path[:-1]:
        current_folder = next((f for f in current_folder.get('folders', []) if f['name'] == p), None)
        if current_folder is None:
            return JsonResponse({'error': 'Invalid path'}, status=400)

    target_file = next((f for f in current_folder.get('files', []) if f['name'] == path[-1]), None)
    if not target_file:
        return JsonResponse({'error': 'File not found'}, status=404)

    # Build the shared file object
    shared_file = {
        "name": name or target_file["name"],
        "path": path,
        "from": from_email,
        "permission": permission
    }

    if 'shared_files' not in target:
        target['shared_files'] = []

    # Optional: prevent duplicate sharing
    for f in target['shared_files']:
        if f["name"] == shared_file["name"] and f["from"] == from_email:
            return JsonResponse({'error': 'Already shared'}, status=409)

    target['shared_files'].append(shared_file)
    save_users(users)
    return JsonResponse({'message': 'File shared successfully'})

#for getting files locally
@csrf_exempt
def serve_file(request):
    email = request.GET.get("email")
    path = request.GET.get("path", "")
    filename = request.GET.get("filename")
    if not all([email, filename]):
        return JsonResponse({"error": "Missing parameters"}, status=400)

    # Clean inputs
    safe_path = os.path.join("data", "uploads", email)
    if path:
        for part in path.split("/"):
        # Skip if any part is the filename
            if part == filename:
                continue
            safe_path = os.path.join(safe_path, part)

    safe_path = os.path.join(safe_path, filename)
    # print('the end apth is:',safe_path)
    if not os.path.exists(safe_path):
        return JsonResponse({"error": "File not found"}, status=404)
    return FileResponse(open(safe_path, "rb"))

#for getting shared folders
@csrf_exempt
def get_shared_folder_content(request):
    try:
        owner_email = request.GET.get('owner_email')
        path = request.GET.get('path', '') 

        if not owner_email:
            return JsonResponse({'error': 'Owner email is required'}, status=400)

        users = load_users()
        owner = next((u for u in users if u['email'] == owner_email), None)
        if not owner:
            return JsonResponse({'error': 'Owner not found'}, status=404)

        folders = owner.get('folders', [])
        current = {'folders': folders}

        if path:
            for part in path.split('/'):
                current = next((f for f in current.get('folders', []) if f['name'] == part), None)
                if not current:
                    return JsonResponse({'error': 'Folder not found'}, status=404)

        return JsonResponse({
            'folders': current.get('folders', []),
            'files': current.get('files', [])
        })

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
def get_shared_items(request):
    try:
        email = request.GET.get('email')
        if not email:
            return JsonResponse({'error': 'Email is required'}, status=400)

        users = load_users()
        user = next((u for u in users if u['email'] == email), None)
        if not user:
            return JsonResponse({'error': 'User not found'}, status=404)

        shared_folders = []
        shared_files = []

        for shared in user.get("shared_folders", []):
            shared_folders.append({
                "name": shared["name"],
                "owner": shared["owner_email"],
                "path": shared.get("path", []),
                "permission": shared.get("permission")
            })

        for shared in user.get("shared_files", []):
            shared_files.append({
                "name": shared["name"],
                "owner": shared.get("from"),
                "path": shared.get("path"),
                "permission": shared.get("permission")
            })

        return JsonResponse({
            "shared_folders": shared_folders,
            "shared_files": shared_files
        }, status=200)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
def rename_shared_file(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST method allowed.'}, status=405)

    try:
        data = json.loads(request.body)
        shared_user_email = data.get('shared_user_email')
        owner_email = data.get('owner_email')
        old_name = data.get('old_name')
        new_name = data.get('new_name')
        path = data.get('path', '')

        print("Shared user:", shared_user_email)
        print("Owner:", owner_email)
        print("Old name:", old_name)
        print("New name:", new_name)
        print("Path string:", path)

        nested_file = False
        if len(path) > 1:
            nested_file = True

        if not all([shared_user_email, owner_email, old_name, new_name]):
            return JsonResponse({'error': 'Missing required fields'}, status=400)

        path_parts = [p for p in path.strip('/').split('/') if p]
        expected_path = path_parts + [old_name]
        print("Expected path:", expected_path)

        with open(USERS_FILE, 'r') as f:
            users = json.load(f)

        shared_user = next((u for u in users if u['email'] == shared_user_email), None)
        owner = next((u for u in users if u['email'] == owner_email), None)

        if not shared_user or not owner:
            return JsonResponse({'error': 'User not found'}, status=404)

        # 🔄 Step 1: Update shared_user.shared_files
        updated = False
        for f in shared_user.get('shared_files', []):
            print("Checking shared file:", f)
            if f['name'] == old_name and f['path'] == expected_path and f['from'] == owner_email:
                f['name'] = new_name
                f['path'][-1] = new_name
                updated = True
                break

        if not updated:
            return JsonResponse({'error': 'Shared file not found or not allowed'}, status=404)

        # 🔄 Step 2: rename in owner's file
        owner_updated = False

        def rename_in_nested_folders(folders, parts):
            print('enter ho gya nested func me')
            if not parts:
                return False
            current_folder = parts[0]
            remaining = parts[1:]
            for folder in folders:
                print("Searching folder:", folder['name'])
                if folder['name'] == current_folder:
                    if len(remaining) == 1:
                        for file in folder.get('files', []):
                            print("Checking file in folder:", file)
                            if file['name'] == old_name:
                                file['name'] = new_name
                                print("✅ Owner's nested file renamed")
                                return True
                    else:
                        return rename_in_nested_folders(folder.get('folders', []), remaining)
            return False

        if nested_file:
            print("📁 Nested file - looking into folders")
            owner_updated = rename_in_nested_folders(owner.get('folders', []), path_parts)
        else:
            print("📁 Root file - checking in files")
            for file in owner.get('files', []):
                print("Checking file:", file)
                if file['name'] == old_name:
                    file['name'] = new_name
                    owner_updated = True
                    print("✅ Owner's root file renamed")
                    break

        if not owner_updated:
            print("⚠️ File not found in owner's records")

        # 🔄 Step 3: Rename on disk
        file_path = os.path.join('data', 'uploads', owner_email, *path_parts, old_name)
        new_file_path = os.path.join('data', 'uploads', owner_email, *path_parts, new_name)

        print("Disk file path:", file_path)
        print("Disk new path:", new_file_path)

        if not os.path.exists(file_path):
            return JsonResponse({'error': 'File does not exist on disk'}, status=404)

        os.rename(file_path, new_file_path)

        # 🔄 Step 4: Save JSON
        with open(USERS_FILE, 'w') as f:
            json.dump(users, f, indent=2)

        return JsonResponse({'message': 'Shared file renamed successfully'})

    except Exception as e:
        print("Error:", e)
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
def rename_shared_folder(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST allowed'}, status=405)

    try:
        data = json.loads(request.body)
        owner_email = data['owner_email']
        shared_email = data['shared_email']
        path = data.get('path', '')  # e.g., "Work/Projects"
        old_name = data['old_name']
        new_name = data['new_name']

        # Load users
        with open(USERS_FILE, 'r') as f:
            users = json.load(f)

        owner = next((u for u in users if u['email'] == owner_email), None)
        shared_user = next((u for u in users if u['email'] == shared_email), None)

        if not owner or not shared_user:
            return JsonResponse({'error': 'User(s) not found'}, status=404)

        # Debug
        print(f"Owner: {owner_email}")
        print(f"Shared: {shared_email}")
        print(f"Old Name: {old_name}")
        print(f"New Name: {new_name}")
        print(f"Path: {path}")

        # Step 1: Update owner's nested folder name
        def update_owner_folder(folders, path_parts):
            for folder in folders:
                if folder['name'] == path_parts[0]:
                    if len(path_parts) == 1:
                        if folder['name'] == old_name:
                            print(f"Renaming owner folder from {old_name} to {new_name}")
                            folder['name'] = new_name
                            return True
                        else:
                            for sub in folder.get('folders', []):
                                if sub['name'] == old_name:
                                    sub['name'] = new_name
                                    print(f"Renamed nested owner folder from {old_name} to {new_name}")
                                    return True
                    else:
                        return update_owner_folder(folder.get('folders', []), path_parts[1:])
            return False

        path_parts = path.strip('/').split('/') if path else []
        updated = update_owner_folder(owner.get('folders', []), path_parts)
        if not updated:
            return JsonResponse({'error': 'Folder not found in owner structure'}, status=404)

        # Step 2: Update shared user's shared_folders
        for f in shared_user.get('shared_folders', []):
            if (f['from'] == owner_email and
                f['path'][:-1] == path_parts and
                f['name'] == old_name):
                print("Updating shared user's folder data...")
                f['name'] = new_name
                f['path'][-1] = new_name

        # Step 3: Rename the folder on disk
        old_disk_path = os.path.join('data','uploads', owner_email, *path_parts, old_name)
        new_disk_path = os.path.join('data','uploads', owner_email, *path_parts, new_name)

        print(f"Renaming on disk: {old_disk_path} → {new_disk_path}")

        if not os.path.exists(old_disk_path):
            return JsonResponse({'error': 'Original folder not found on disk'}, status=404)

        if os.path.exists(new_disk_path):
            return JsonResponse({'error': 'New folder name already exists on disk'}, status=400)

        os.rename(old_disk_path, new_disk_path)

        # Save back to users.json
        with open(USERS_FILE, 'w') as f:
            json.dump(users, f, indent=2)

        return JsonResponse({'message': 'Shared folder renamed successfully.'})

    except Exception as e:
        print("Error:", str(e))
        return JsonResponse({'error': str(e)}, status=500)


def delete_folder_from_structure(folder_list, path):
    """ Recursively delete folder from nested folder structure """
    if not path:
        return False

    current = path[0]
    for folder in folder_list:
        if folder["name"] == current:
            if len(path) == 1:
                folder_list.remove(folder)
                return True
            else:
                return delete_folder_from_structure(folder.get("folders", []), path[1:])
    return False

@csrf_exempt
def delete_shared_folder(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST method allowed'}, status=405)

    try:
        data = json.loads(request.body)
        shared_user_email = data.get('shared_user_email')
        owner_email = data.get('owner_email')
        path = data.get('path', [])
        folder_name = data.get('folder_name')

        if not all([shared_user_email, owner_email, path, folder_name]):
            return JsonResponse({'error': 'Missing data'}, status=400)

        users = load_users()

        # 1. Delete from owner’s folder structure
        
        for user in users:
            if user["email"] == owner_email:
                delete_folder_from_structure(user.get("folders", []), path + [folder_name])
                break

        # 2. Delete from disk
        folder_path = os.path.join('data', 'uploads', owner_email, *path, folder_name)
        if os.path.exists(folder_path):
            shutil.rmtree(folder_path)

        # 3. Delete from shared user's shared_folders list
        for user in users:
            if user["email"] == shared_user_email:
                user["shared_folders"] = [
                    f for f in user.get("shared_folders", [])
                    if not (
                        f.get("owner_email") == owner_email and
                        f.get("path") == '/'.join(path) and
                        f.get("name") == folder_name
                    )
                ]
                break

        save_users(users)
        return JsonResponse({'success': True})

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
def get_shared_file(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST method allowed.'}, status=405)

    try:
        data = json.loads(request.body)

        owner = data.get('owner')         # e.g. "t@g.com"
        path = data.get('path', [])       # e.g. ["hello", "one"]
        file_name = data.get('file_name') # e.g. "check.jpg"

        if not all([owner, file_name]) or not isinstance(path, list):
            return JsonResponse({'error': 'Missing or invalid data.'}, status=400)

        file_path = os.path.join(settings.MEDIA_ROOT, 'uploads', owner, *path, file_name)

        if not os.path.exists(file_path):
            return JsonResponse({'error': 'File not found.'}, status=404)

        # Return the file as a stream
        return FileResponse(open(file_path, 'rb'))

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    
# // rag setup
@csrf_exempt  # remove if you use proper CSRF tokens
def rag_chat(request):
    if request.method == "POST":
        try:
            body = json.loads(request.body)
            question = body.get("question")
            user = body.get("from")  # optional: sender info

            if not question:
                return JsonResponse({"error": "No question provided"}, status=400)

            answer = main(question)
            return JsonResponse({"answer": answer})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "Invalid request method"}, status=405)