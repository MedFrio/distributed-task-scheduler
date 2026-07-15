param(
    [ValidateSet("normal", "crash", "timeout", "p1", "p2")]
    [string]$Mode = "normal",

    [string]$HostName = "localhost",

    [string]$PythonCommand = "python"
)

function Start-Worker {
    param([string]$Command)

    Start-Process powershell `
        -ArgumentList "-NoExit", "-Command", $Command
}

switch ($Mode) {
    "normal" {
        Start-Worker "$PythonCommand 2_slave.py --name slave-1 --host $HostName --port 18862"
        Start-Worker "$PythonCommand 2_slave.py --name slave-2 --host $HostName --port 18862"
        Start-Worker "$PythonCommand 2_slave.py --name slave-3 --host $HostName --port 18862"
    }

    "crash" {
        Start-Worker "$PythonCommand 4_slave_crash.py --name slave-1 --host $HostName --port 18863 --crash-after 1"
        Start-Worker "$PythonCommand 2_slave.py --name slave-2 --host $HostName --port 18863"
        Start-Worker "$PythonCommand 2_slave.py --name slave-3 --host $HostName --port 18863"
    }

    "timeout" {
        Start-Worker "$PythonCommand 6_slave_timeout.py --name slave-1 --host $HostName --port 18864 --crash-after 1"
        Start-Worker "$PythonCommand 6_slave_timeout.py --name slave-2 --host $HostName --port 18864 --slow-first 10"
        Start-Worker "$PythonCommand 6_slave_timeout.py --name slave-3 --host $HostName --port 18864"
    }

    "p1" {
        # Tarte aux pommes avec dépendances — esclaves normaux, port 18865
        Start-Worker "$PythonCommand 6_slave_timeout.py --name slave-1 --host $HostName --port 18865"
        Start-Worker "$PythonCommand 6_slave_timeout.py --name slave-2 --host $HostName --port 18865"
        Start-Worker "$PythonCommand 6_slave_timeout.py --name slave-3 --host $HostName --port 18865"
    }

    "p2" {
        # Tous les esclaves crashent après 1 tâche pour déclencher le timeout global
        Start-Worker "$PythonCommand 6_slave_timeout.py --name slave-1 --host $HostName --port 18866 --crash-after 1"
        Start-Worker "$PythonCommand 6_slave_timeout.py --name slave-2 --host $HostName --port 18866 --crash-after 1"
        Start-Worker "$PythonCommand 6_slave_timeout.py --name slave-3 --host $HostName --port 18866 --crash-after 1"
    }
}
