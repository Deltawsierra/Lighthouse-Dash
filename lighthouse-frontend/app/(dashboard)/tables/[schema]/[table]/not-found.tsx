'use client';

import { Result, Button } from 'antd';
import { useRouter } from 'next/navigation';

export default function NotFound() {
  const router = useRouter();
  
  return (
    <div className="flex items-center justify-center min-h-[calc(100vh-64px)]">
      <Result
        status="404"
        title="Table Not Found"
        subTitle="No lookup table is registered under that schema and name, or you don't have access to it."
        extra={
          <Button 
            type="primary" 
            onClick={() => router.push('/')}
            data-testid="button-go-home"
          >
            Back to overview
          </Button>
        }
        data-testid="not-found-result"
      />
    </div>
  );
}
