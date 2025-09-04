import React, { useEffect, useState, useContext } from "react";
import { UserContext } from "../context/UserContext";

function Shared() {
  const { state } = useContext(UserContext);
  const [sharedFolders, setSharedFolders] = useState([]);
  const [sharedFiles, setSharedFiles] = useState([]);
  const [filePreviews, setFilePreviews] = useState({}); // { filename: url }

  const [currentPath, setCurrentPath] = useState([]); // for breadcrumb navigation
  const [currentOwner, setCurrentOwner] = useState(null);
  const [folderContent, setFolderContent] = useState({ folders: [], files: [] });

  useEffect(() => {
    const fetchSharedItems = async () => {
      try {
        const res = await fetch(`http://localhost:8000/api/get-shared-items?email=${state?.user?.email}`);
        const data = await res.json();
        if (res.ok) {
          // console.log(data)
          setSharedFolders(data.shared_folders || []);
          setSharedFiles(data.shared_files || []);
        } else {
          console.error("Error fetching shared items:", data.error);
        }
      } catch (err) {
        console.error("Fetch error:", err);
      }
    };

    fetchSharedItems();
  }, [state?.user?.email]);

  useEffect(() => {
    sharedFiles.forEach(async (file) => {
      try {
        const pathWithoutFilename = file.path.slice(0, -1).join("/");
        const res = await fetch(
          `http://localhost:8000/api/serve-file?email=${file.owner}&path=${pathWithoutFilename}&filename=${file.name}`
        );
        if (res.ok) {
          const blob = await res.blob();
          const url = URL.createObjectURL(blob);
          setFilePreviews((prev) => ({ ...prev, [file.name]: url }));
        }
      } catch (err) {
        console.error("Preview fetch failed for", file.name, err);
      }
    });
  }, [sharedFiles]);

  const enterFolder = async (folder) => {
    const newPath = [...currentPath, folder.name];
    setCurrentPath(newPath);
    setCurrentOwner(folder.owner);
    await fetchFolderContent(folder.owner, newPath);
  };

  const goBack = async () => {
    if (currentPath.length === 0) return;
    const newPath = currentPath.slice(0, -1);
    setCurrentPath(newPath);
    await fetchFolderContent(currentOwner, newPath);
  };

  const fetchFolderContent = async (owner, pathArray) => {
    const pathStr = pathArray.join("/");
    const res = await fetch(
      `http://localhost:8000/api/get-shared-folders?owner_email=${owner}&path=${pathStr}`
    );
    const data = await res.json();
    if (res.ok) {
      setFolderContent(data);
    }
  };

  const fetchFilePreview = async (owner, pathArray, filename) => {
    const pathStr = pathArray.join("/");
    const res = await fetch(
      `http://localhost:8000/api/serve-file?email=${owner}&path=${pathStr}&filename=${filename}`
    );
    if (res.ok) {
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      setFilePreviews((prev) => ({ ...prev, [filename]: url }));
    }
  };

  useEffect(() => {
    folderContent.files.forEach((file) => {
      if (!filePreviews[file.name]) {
        fetchFilePreview(currentOwner, currentPath, file.name);
      }
    });
  }, [folderContent]);

  const renameFile = async ({ shared_user_email, owner_email, path, old_name, new_name }) => {
    const res = await fetch("http://localhost:8000/api/rename-shared-file/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        shared_user_email,
        owner_email,
        path: path.join("/"),
        old_name,
        new_name,
      }),
    });
    console.log("Rename response:", await res.json());
    return await res.json();
  };

  const renameSharedFolder = async ({ shared_user_email, owner_email, path, old_name, new_name }) => {
    try {
      const response = await fetch("http://localhost:8000/api/rename-shared-folder/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          shared_user_email,
          owner_email,
          path: path.join("/"),
          old_name,
          new_name,
        }),
      });

      const result = await response.json();

      if (response.ok && result.success) {
        // Optional: Refresh UI by refetching folder content
        alert("Folder renamed successfully");
        return true;
      } else {
        alert("Rename failed: " + result.error);
        return false;
      }
    } catch (error) {
      console.error("Rename error:", error);
      alert("Something went wrong while renaming the folder.");
      return false;
    }
  };
  const deleteSharedFolder = async ({ shared_user_email, owner_email, path, folder_name }) => {
    try {
      const response = await fetch("http://localhost:8000/api/delete-shared-folder/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          shared_user_email,
          owner_email,
          path,
          folder_name,
        }),
      });

      const result = await response.json();
      if (response.ok && result.success) {
        alert("Folder deleted successfully");
        return true;
      } else {
        alert("Delete failed: " + result.error);
        return false;
      }
    } catch (error) {
      console.error("Delete error:", error);
      alert("Something went wrong while deleting the folder.");
      return false;
    }
  };

  return (
    <div className="p-6">
      <h2 className="text-2xl font-bold mb-4">Shared Items</h2>

      {currentPath.length === 0 ? (
        <>
          <h3 className="text-xl mb-2 text-white">Shared Folders</h3>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
            {sharedFolders.map((folder, i) => (
              <div
                key={i}
                className="bg-zinc-800 p-4 rounded cursor-pointer hover:bg-zinc-700 text-white"
                onClick={() => enterFolder(folder)}
              >
                <div className="flex items-center justify-between">
                  <span>📁 {folder.name} ({folder.permission})</span>
                  {folder.permission === "edit" && (
                    <div className="space-x-2 text-sm">
                      <button className="text-yellow-400 hover:underline" onClick={(e) => { e.stopPropagation(); alert(`Rename ${folder.name}`); }}>Rename</button>
                      <button className="text-red-400 hover:underline" onClick={(e) => { e.stopPropagation(); alert(`Delete ${folder.name}`); }}>Delete</button>
                    </div>
                  )}
                </div>

              </div>
            ))}
          </div>

          <h3 className="text-xl mt-6 mb-2 text-white">Shared Files</h3>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
            {sharedFiles.map((file, idx) => (
              <div key={idx} className="bg-white p-3 rounded shadow">
                <p className="font-semibold">{file.name}</p>
                <p className="text-sm text-gray-500">Owner: {file.owner}</p>
                {file.permission === "edit" && (
                  <div className="mt-2 space-x-2 text-sm">
                    <button
                      className="text-yellow-600 hover:underline"
                      onClick={async () => {
                        const newName = prompt("Enter new name:", file.name);
                        if (!newName || newName === file.name) return;

                        const path = (file.path || [...currentPath, file.name]).slice(0, -1); // remove filename
                        const result = await renameFile({
                          shared_user_email: state.user.email,
                          owner_email: file.owner,
                          path,
                          old_name: file.name,
                          new_name: newName,
                        });


                        if (result.success) {
                          alert("Renamed successfully");
                          window.location.reload();
                        } else {
                          alert("Rename failed: " + result.error);
                        }
                      }}
                    >
                      Rename
                    </button>

                    <button className="text-red-600 hover:underline" onClick={() => alert(`Delete ${file.name}`)}>Delete</button>
                  </div>
                )}

                {filePreviews[file.name] ? (
                  <img
                    src={filePreviews[file.name]}
                    alt={file.name}
                    className="mt-2 w-full h-32 object-cover rounded"
                  />
                ) : (
                  <p className="text-gray-400 mt-2">Loading preview...</p>
                )}
              </div>
            ))}
          </div>
        </>
      ) : (
        <>
          {/* Path Breadcrumb */}
          <div className="text-white mb-4">
            <button
              className="text-blue-400 underline mr-2"
              onClick={goBack}
              disabled={currentPath.length === 0}
            >
              ⬅ Back
            </button>
            <span>{["Root", ...currentPath].join(" / ")}</span>
          </div>

          {/* Inside Folder Content */}
          <h3 className="text-xl mb-2 text-white">Folders</h3>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
            {folderContent.folders.map((folder, i) => (
              <div
                key={i}
                className="bg-zinc-800 p-4 rounded cursor-pointer hover:bg-zinc-700 text-white"
                onClick={() => enterFolder({ name: folder.name, owner: currentOwner })}
              >
                <div className="flex items-center justify-between">
                  <span>📁 {folder.name}</span>
                  {folder.permission === "edit" && (
                    <div className="space-x-2 text-sm">
                      <button className="text-yellow-400 hover:underline" onClick={async (e) => {
                        e.stopPropagation();
                        console.log('hi')
                        const newName = prompt("Enter new name:", folder.name);
                        if (!newName || newName === folder.name) return;

                        const success = await renameSharedFolder({
                          shared_user_email: state.user.email,
                          owner_email: currentOwner,
                          path: currentPath,
                          old_name: folder.name,
                          new_name: newName,
                        });

                        if (success) {
                          await fetchFolderContent(currentOwner, currentPath);
                        }
                      }}>
                        Rename
                      </button>
                      <hr />
                      <button
                        className="text-red-400 hover:underline"
                        onClick={async (e) => {
                          e.stopPropagation();
                          const confirmed = window.confirm(`Are you sure you want to delete '${folder.name}'?`);
                          if (!confirmed) return;

                          const success = await deleteSharedFolder({
                            shared_user_email: state.user.email,
                            owner_email: currentOwner,
                            path: currentPath,
                            folder_name: folder.name,
                          });

                          if (success) {
                            await fetchFolderContent(currentOwner, currentPath);
                          }
                        }}
                      >
                        Delete
                      </button>

                    </div>
                  )}
                </div>

              </div>
            ))}
          </div>

          <h3 className="text-xl mt-6 mb-2 text-white">Files</h3>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
            {folderContent.files.map((file, idx) => (
              <div key={idx} className="bg-white p-3 rounded shadow">
                <p className="font-semibold">{file.name}</p>
                {filePreviews[file.name] ? (
                  <img
                    src={filePreviews[file.name]}
                    alt={file.name}
                    className="mt-2 w-full h-32 object-cover rounded"
                  />
                ) : (
                  <p className="text-gray-400 mt-2">Loading preview...</p>
                )}
                {file.permission === "edit" && (
                  <div className="mt-2 space-x-2 text-sm">
                    <button className="text-yellow-600 hover:underline" onClick={() => alert(`Rename ${file.name}`)}>Rename</button>
                    <button className="text-red-600 hover:underline" onClick={() => alert(`Delete ${file.name}`)}>Delete</button>
                  </div>
                )}

              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

export default Shared;
