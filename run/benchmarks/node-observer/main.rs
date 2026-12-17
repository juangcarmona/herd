use std::{fs, io::{Read, Write}, net::{SocketAddr, TcpStream}, thread, time::{Duration, Instant}};

fn main() {
    println!("ready"); std::io::stdout().flush().expect("flush");
    let mut cycles = 0u64;
    loop {
        let started = Instant::now();
        let load = fs::read_to_string("/proc/loadavg").expect("loadavg").split_whitespace().next().unwrap_or("").to_owned();
        let memory = fs::read_to_string("/proc/meminfo").expect("meminfo").lines().take(4).collect::<Vec<_>>().join(";");
        let addr: SocketAddr = "127.0.0.1:18765".parse().unwrap();
        let mut stream = TcpStream::connect_timeout(&addr, Duration::from_secs(2)).expect("fixture connect");
        stream.set_read_timeout(Some(Duration::from_secs(2))).expect("timeout");
        stream.write_all(b"GET /api/system/status HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n").expect("request");
        let mut response = Vec::new(); stream.read_to_end(&mut response).expect("response");
        let body = response.split(|b| *b == b'\n').skip_while(|line| !line.is_empty() && *line != b"\r").skip(1).flatten().copied().collect::<Vec<_>>();
        assert_eq!(body, b"{\"id\":\"fixed\",\"version\":\"1.0\",\"status\":\"UP\"}");
        cycles += 1;
        println!("cycle:{cycles}:{}:{}", load, memory.len()); std::io::stdout().flush().expect("flush");
        thread::sleep(Duration::from_millis(100).saturating_sub(started.elapsed()));
    }
}
