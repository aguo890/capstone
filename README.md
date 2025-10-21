# Dockerization of the Testing Lab Facility

## Note:
The server is a shared resource, meaning, your actions may affect other's work (for the moment). **Before** continuing with this tutorial, run `docker ps` in your terminal and verify that there are **NO** containers running. You should see the following if NO containers are running.
```
CONTAINER ID   IMAGE     COMMAND   CREATED   STATUS    PORTS     NAMES
```

If you see something other than this, you can simply connect to the frontend/backend via localhost:3000/localhost:8000, respectively.

## How to use (Initial Setup):

1. Make sure you are in the same directory as the `docker-compose.yml` file (you can check by running the following command in your terminal)
```bash
ls
```

You should see a list of files, and among those: `docker-compose.yml`
2. If this is the first time you are setting up the environment run the following (otherwise, continue to step 3)
```bash
docker-compose build --no-cache
```
3. Now, bring up the containers
```bash
docker-compose up -d
```
You should see something like the following:
```bash
✔ Network senior-design-jega_default  Created                                                                                          0.1s 
✔ Container fastapi-backend           Started                                                                                          0.3s 
✔ Container react-frontend            Started  
```
If you don't see the above, refer to the FAQ or reach out to Gustavo.

### The services are now up and running!

## FAQ

### Why can't I connect to the website?

This is likely because your ports are not forwarded for localhost (from the server to your computer). To try and fix this, do the following:
1. Go to your VSCODE
2. Click on the SSH icon in the bottom left
3. Click `Connect to Host...`
4. Click on `Configure SSH Hosts...`
5. Click on the top option
6. Make your entry for the Gateway server to look like the following (Change the username (i.e. aaron, evelina, joe, etc)):
```bash
Host Gateway
    HostName 161.253.73.112
    User <YOUR-USERNAME>
    LocalForward 3000 localhost:3000
    LocalForward 8000 localhost:8000
```
7. Try to connect again and open the website on your local device

### How can I setup port forwarding without VSCode?

If you are connecting to the server via terminal use the following command:
```bash
ssh -L 3001:localhost:3000 -L 8001:localhost:8000 <USERNAME>@161.253.73.112
```

If you are using something else, google how to enable localhost port-forwarding over SSH




