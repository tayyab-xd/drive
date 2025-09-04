import { createContext, useReducer, useEffect } from "react";

const initialState = {
  user: JSON.parse(localStorage.getItem("user")) || null,
  folders: [],
  files: [],
  currentPath: [],
};

export const UserContext = createContext();

const reducer = (state, action) => {
  switch (action.type) {
    case "LOGIN":
      // console.log(action.payload)
      localStorage.setItem("user", JSON.stringify(action.payload.user));
      return { ...state, user: action.payload };

    case "LOGOUT":
      localStorage.removeItem("user");
      return { ...state, user: null, folders: [], currentPath: [] };

    case "SET_FOLDERS":
      // console.log(action.payload)
      return { ...state, folders: action.payload };

    case "ENTER_FOLDER":
      return { ...state, currentPath: [...state.currentPath, action.payload] };

    case "GO_BACK":
      return {
        ...state,
        currentPath: state.currentPath.slice(0, -1),
      };
    case "SET_FILES":
      return { ...state, files: action.payload };

    default:
      return state;
  }
};

export const UserProvider = ({ children }) => {
  const [state, dispatch] = useReducer(reducer, initialState);


  // Fetch folders whenever path or user changes
  useEffect(() => {
    if (state.user?.email) {
      fetchFolders(state.user.email, state.currentPath);
    }
  }, [state.currentPath, state.user]);

  const fetchFolders = async (email, pathArr) => {
    try {
      // console.log('Fetching folders')
      const path = Array.isArray(pathArr) ? pathArr.join("/") : "";
      const res = await fetch(`http://localhost:8000/api/get-folders/?email=${email}&path=${path}`);
      const data = await res.json();
      // console.log(data)
      dispatch({ type: "SET_FOLDERS", payload: data.folders || [] });
    } catch (err) {
      console.error("Fetch folders error:", err);
    }
  };

  const createFolder = async (folderName) => {
    console.log(state)
    if (!state.user?.email || !folderName) return;
    try {
      const res = await fetch("http://localhost:8000/api/create-folder/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: state.user.email,
          folder_name: folderName,
          path: state.currentPath.join("/"),
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        console.error("Create folder error:", data.error);
      } else {
        console.log("Folder created:", data.message);
        fetchFolders(state.user.email, state.currentPath); // Refresh after create
      }
    } catch (err) {
      console.error("Create folder network error:", err);
    }
  };

  const enterFolder = (folderName) => {
    dispatch({ type: "ENTER_FOLDER", payload: folderName });
  };

  const goBack = () => {
    dispatch({ type: "GO_BACK" });
  };

  const fetchFiles = async (email, pathArray) => {
    const path = pathArray.join("/");
    try {
      const response = await fetch(`http://localhost:8000/api/get-files/?email=${email}&path=${path}`);
      const data = await response.json();

      if (response.ok) {
        // console.log("Files:", data.files);
        dispatch({ type: "SET_FILES", payload: data.files || [] });
      } else {
        console.error("Error:", data.error);
      }
    } catch (error) {
      console.error("Failed to fetch files:", error);
    }
  };


  //upload files functions
  const handleFileUpload = async (event, currentPath, userEmail) => {
    const file = event.target.files[0];
    if (!file) return;
    const formData = new FormData();
    formData.append("file", file);
    formData.append("email", userEmail);
    formData.append("path", currentPath.join("/")); 
    console.log(formData.get("file"));
    console.log(formData.get("email"));
    console.log(formData.get("path"));
    try {
      const response = await fetch("http://localhost:8000/api/upload-file/", {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        alert(`Error: ${data.error || "Something went wrong"}`);
      } else {
        // alert("File uploaded successfully!");
        fetchFolders(state.user.email, state.currentPath);
        fetchFiles(userEmail, currentPath);

      }
    } catch (err) {
      alert("Upload failed. Check console.");
      console.error("Upload error:", err);
    }
  };

  // Fetch files whenever path or user changes
  useEffect(() => {
    if (state.user?.email) {
      fetchFiles(state.user.email, state.currentPath);
    }
  }, [state.currentPath, state.user]);



  return (
    <UserContext.Provider
      value={{
        state,
        dispatch,
        createFolder,
        fetchFolders,
        enterFolder,
        handleFileUpload,
        goBack,
        fetchFiles
      }}
    >
      {children}
    </UserContext.Provider>
  );
};
